import uuid
from app.core.exceptions import PaymentFailedException, ValidationBusinessException
from app.domain.interfaces import PaymentGateway, PricingStrategy


# ==============================================================================
# PRINCIPIO SOLID: O - Open/Closed Principle (OCP)
# Una tarifa nueva amplía el cálculo mediante PricingStrategy. La API
# debe admitir su nombre y el registro debe asociarlo con la estrategia.
#
# PRINCIPIO SOLID: L - Liskov Substitution Principle (LSP)
# Cualquier subclase de PricingStrategy puede sustituir a la clase base sin
# alterar el comportamiento esperado: todas reciben base_price > 0 y retornan
# un importe no negativo redondeado a 2 decimales.
# ==============================================================================
class StandardPricingStrategy(PricingStrategy):
    @property
    def tier_name(self) -> str:
        return "standard"

    def calculate_unit_price(self, base_price: float) -> float:
        return round(base_price, 2)


class VipPricingStrategy(PricingStrategy):
    @property
    def tier_name(self) -> str:
        return "vip"

    def calculate_unit_price(self, base_price: float) -> float:
        # Incluye 50% adicional por acceso preferencial
        return round(base_price * 1.50, 2)


class StudentPricingStrategy(PricingStrategy):
    @property
    def tier_name(self) -> str:
        return "student"

    def calculate_unit_price(self, base_price: float) -> float:
        # 25% de descuento estudiantil
        return round(base_price * 0.75, 2)


PRICING_STRATEGIES: dict[str, PricingStrategy] = {
    "standard": StandardPricingStrategy(),
    "vip": VipPricingStrategy(),
    "student": StudentPricingStrategy(),
}


def get_pricing_strategy(tier: str) -> PricingStrategy:
    strategy = PRICING_STRATEGIES.get(tier.lower())
    if not strategy:
        raise ValidationBusinessException(
            f"Tipo de entrada '{tier}' no soportado. Use: standard, vip o student."
        )
    return strategy


# ==============================================================================
# PRINCIPIO SOLID: L - Liskov Substitution Principle (LSP)
# Ambas implementaciones de PaymentGateway respetan el mismo contrato:
# retornan un string de referencia o lanzan PaymentFailedException.
# PurchaseService puede usar cualquiera de las dos de forma intercambiable.
# ==============================================================================
class SimulatedPaymentGateway(PaymentGateway):
    def charge(self, amount: float, user_id: int, event_id: int) -> str:
        return f"PAY-{uuid.uuid4().hex[:10].upper()}"


class FailingPaymentGateway(PaymentGateway):
    def charge(self, amount: float, user_id: int, event_id: int) -> str:
        raise PaymentFailedException(
            message="Pago rechazado por la pasarela simulada: se ejecuta ROLLBACK ACID.",
            details={"amount": amount, "user_id": user_id, "event_id": event_id},
        )
