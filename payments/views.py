
import hmac
import hashlib
import base64
import json
import logging
from django.conf import settings
from django.db import transaction
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from cart.models import CartItem
from cashfree_pg.models.order_meta import OrderMeta
from cashfree_pg.api_client import Cashfree
from cashfree_pg.models.create_order_request import CreateOrderRequest
from cashfree_pg.models.customer_details import CustomerDetails

from .serializers import  VerifyPaymentSerializer
from orders.models import Order, build_shipping_address_snapshot
from orders.serializers import *
from orders.utils import (
    send_order_invoice_email,
    send_admin_new_order_alert,
)
from orders.utils_invoice import generate_invoice_pdf


from .models import PendingOrder
from orders.utils import generate_order_number
from addresses.models import Address

logger = logging.getLogger(__name__)


@transaction.atomic
def finalize_cashfree_order(order_number):
    pending = (
        PendingOrder.objects
        .select_for_update()
        .filter(order_number=order_number)
        .first()
    )
    order = Order.objects.select_for_update().filter(
        order_number=order_number
    ).first()

    if pending is None:
        if order is None:
            raise PendingOrder.DoesNotExist
        return order, False

    address = (
        Address.objects.filter(pk=pending.address_id).first()
        if pending.address_id
        else None
    )
    address_snapshot = build_shipping_address_snapshot(address)
    address_snapshot.update({
        key: value
        for key, value in (pending.shipping_address_snapshot or {}).items()
        if key in address_snapshot
    })

    if order is None:
        total_quantity = sum(item["quantity"] for item in pending.cart_data)
        order = Order.objects.create(
            user=pending.user,
            order_number=order_number,
            total_quantity=total_quantity,
            subtotal_amount=pending.subtotal,
            discount_amount=pending.discount,
            shipping_amount=pending.shipping,
            gst_amount=pending.gst,
            total_amount=pending.total,
            address=address,
            **address_snapshot,
            payment_method="ONLINE",
            payment_status="PAID",
        )
    else:
        total_quantity = sum(item["quantity"] for item in pending.cart_data)
        if order.total_quantity != total_quantity:
            order.total_quantity = total_quantity
            order.save(update_fields=["total_quantity"])

    existing_variant_ids = set(
        order.items.values_list("variant_id", flat=True)
    )
    missing_items = [
        item for item in pending.cart_data
        if item["variant_id"] not in existing_variant_ids
    ]
    created_items = create_order_items(order, missing_items)

    for _, variant, quantity in created_items:
        variant.stock -= quantity
        variant.save(update_fields=["stock"])

    if order.items.count() < len(pending.cart_data):
        raise ValueError("Order items could not be fully created")

    CartItem.objects.filter(user=pending.user).delete()
    pending.delete()

    return order, bool(created_items)



def get_cashfree_client():
    if settings.CASHFREE_ENVIRONMENT.lower() == "production":
        Cashfree.XEnvironment = Cashfree.PRODUCTION
    else:
        Cashfree.XEnvironment = Cashfree.SANDBOX

    Cashfree.XClientId = settings.CASHFREE_CLIENT_ID
    Cashfree.XClientSecret = settings.CASHFREE_CLIENT_SECRET

    return Cashfree()

    

# # =========================================================
# # CREATE CASHFREE ORDER
# # =========================================================

class CreateCashfreeOrderAPIView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        try:
            user = request.user
            

            logger.info("Cashfree order creation started for user %s", user.id)

            data = request.data.copy()


            address = Address.objects.filter(user=user, is_default=True).first()
            if not address:
               address = Address.objects.filter(user=user).last()

            data["payment_method"] = "ONLINE"
            data["address_id"] = address.id   #  IMPORTANT

            serializer = OrderCreateSerializer(
    data=data,
    context={"request": request}
)

            if not serializer.is_valid():
                logger.warning("Cashfree order serializer rejected input: %s", serializer.errors)
                return Response(serializer.errors, status=400)

            data = serializer.validated_data

            order_number = generate_order_number()
            total_amount = round(float(data["total"]), 2)
            customer = CustomerDetails(
                customer_id=f"user_{user.id}",
                customer_name=user.username,
                customer_email=user.email,
                customer_phone=data["address_obj"].phone
            )

            order_meta = OrderMeta(
                # return_url="http://localhost:3000/payment-success?order_id={order_id}"
                return_url="https://luvarastore.com/payment-success?order_id={order_id}",
                notify_url="https://api.luvarastore.com/api/payments/webhook/",
            )

            order_request = CreateOrderRequest(
                order_id=order_number,
                order_amount=total_amount,
                order_currency="INR",
                customer_details=customer,
                order_meta=order_meta
            )

            cashfree = get_cashfree_client()

            response = cashfree.PGCreateOrder(
                x_api_version="2023-08-01",
                create_order_request=order_request
            )

            logger.info("Cashfree payment session created for order %s", order_number)

            # SAVE PENDING
            PendingOrder.objects.create(
                user=user,
                order_number=order_number,
                cart_data=[
                    build_order_item_snapshot(
                        item.variant,
                        item.quantity,
                        request=request,
                    )
                    for item in data["cart_items"]
                ],
                subtotal=data["subtotal"],
                discount=data["discount"],
                shipping=data["shipping_amount"],
                gst=data["gst_amount"],
                total=data["total"],
                address_id=data["address_obj"].id,
                shipping_address_snapshot=build_shipping_address_snapshot(
                    data["address_obj"]
                ),
            )

            logger.info("Pending order saved for order %s", order_number)

            return Response({
                "order_number": order_number,
                "payment_session_id": response.data.payment_session_id,
                "cf_order_id": response.data.cf_order_id
            })

        except Exception as e:
            logger.exception("Cashfree order creation failed")
            return Response({"error": str(e)}, status=500)
        

# # =========================================================
# # VERIFY PAYMENT (BACKUP)
# # =========================================================

class VerifyCashfreePaymentAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            logger.info("Cashfree payment verification started")

            serializer = VerifyPaymentSerializer(data=request.data)

            if not serializer.is_valid():
                logger.warning("Cashfree verify serializer rejected input: %s", serializer.errors)
                return Response(serializer.errors, status=400)

            order_number = serializer.validated_data["order_id"]
            logger.info("Verifying Cashfree order %s", order_number)

            cashfree = get_cashfree_client()

            response = cashfree.PGFetchOrder(
                x_api_version="2023-08-01",
                order_id=order_number
            )

            logger.info(
                "Cashfree status for order %s: %s",
                order_number,
                response.data.order_status,
            )

        except Exception as e:
            logger.exception("Cashfree payment verification failed")
            return Response({"payment_status": "PENDING"})

        if response.data.order_status == "PAID":
            order, created = finalize_cashfree_order(order_number)

            if not created:
                logger.info("Cashfree order %s was already finalized", order_number)
                return Response({"payment_status": "PAID"})

            try:
                pdf_path = generate_invoice_pdf(order)
                send_order_invoice_email(order, pdf_path)
                send_admin_new_order_alert(order)
            except Exception:
                logger.exception(
                    "Post-payment invoice or email processing failed for order %s",
                    order_number,
                )

            return Response({
                "message": "Order created successfully",
                "order_id": order.id,
                "order_number": order.order_number,

                "subtotal": float(order.subtotal_amount),
                "discount": float(order.discount_amount),
                "shipping": float(order.shipping_amount),
                "gst_percentage": float(order.gst_percentage),
                "gst_amount": float(order.gst_amount),
                "total_amount": float(order.total_amount),

                "payment_method": "ONLINE",
                "payment_status": order.payment_status,
                "coupon_code": None,
            }, status=201)

        elif response.data.order_status in ["ACTIVE", "PENDING"]:
            logger.info("Cashfree payment is still pending for order %s", order_number)
            return Response({"payment_status": "PENDING"})

        elif response.data.order_status in [
            "EXPIRED",
            "TERMINATED",
            "TERMINATION_REQUESTED",
        ]:
            logger.warning("Cashfree payment failed for order %s", order_number)
            PendingOrder.objects.filter(order_number=order_number).delete()
            return Response({"payment_status": "FAILED"})

        else:
            logger.warning(
                "Cashfree returned unknown status %s for order %s",
                response.data.order_status,
                order_number,
            )
            return Response({"payment_status": "PENDING"})
        

# # =========================================================
# # WEBHOOK (PRIMARY SOURCE )
# # =========================================================

class CashfreeWebhookAPIView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        try:
            logger.info("Cashfree webhook received")

            payload = request.body
            timestamp = request.headers.get("x-webhook-timestamp", "")
            received_signature = request.headers.get("x-webhook-signature", "")

            generated_signature = base64.b64encode(
                hmac.new(
                    settings.CASHFREE_CLIENT_SECRET.encode(),
                    timestamp.encode() + payload,
                    hashlib.sha256
                ).digest()
            ).decode()

            if not timestamp or not received_signature or not hmac.compare_digest(
                received_signature,
                generated_signature,
            ):
                logger.warning("Cashfree webhook signature validation failed")
                return Response({"error": "Invalid signature"}, status=400)

            data = json.loads(payload)
            event = data.get("type")

            logger.info("Cashfree webhook event: %s", event)

            if event in ["PAYMENT_SUCCESS_WEBHOOK", "PAYMENT_FAILED_WEBHOOK"]:

                payment = data["data"]["payment"]
                order_data = data["data"]["order"]

                order_number = order_data["order_id"]

                logger.info("Cashfree webhook relates to order %s", order_number)

                if payment["payment_status"] == "SUCCESS":
                    order, created = finalize_cashfree_order(order_number)
                    if created:
                        try:
                            pdf_path = generate_invoice_pdf(order)
                            send_order_invoice_email(order, pdf_path)
                            send_admin_new_order_alert(order)
                        except Exception:
                            logger.exception(
                                "Post-webhook invoice or email processing failed for order %s",
                                order_number,
                            )
                        logger.info("Order %s finalized from Cashfree webhook", order_number)
                    else:
                        logger.info("Cashfree order %s was already processed", order_number)

                else:
                    logger.warning("Cashfree payment failed for order %s", order_number)

            return Response({"status": "ok"})

        except Exception as e:
            logger.exception("Cashfree webhook processing failed")
            return Response({"error": str(e)}, status=500)

















