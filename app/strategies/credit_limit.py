"""The original 13/20 credit-hour rule expressed as interchangeable policies."""
from abc import ABC, abstractmethod


class CreditLimitStrategy(ABC):
    @abstractmethod
    def maximum_credits(self):
        """Return the maximum academic credit load."""


class StandardCreditLimit(CreditLimitStrategy):
    def maximum_credits(self):
        return 13


class ExtendedCreditLimit(CreditLimitStrategy):
    def maximum_credits(self):
        return 20


def select_credit_limit(cgpa):
    if cgpa is not None and cgpa >= 2.0:
        return ExtendedCreditLimit()

    return StandardCreditLimit()
