import logging

import requests

log = logging.getLogger(__name__)


class BillingClient:
    def __init__(self, base_url, api_key):
        self.base_url = base_url
        self.api_key = api_key

    def get_invoice(self, invoice_id):
        response = requests.get(
            f"{self.base_url}/invoices/{invoice_id}",
            headers={"Authorization": f"Bearer {self.api_key}"},
            timeout=10,
        )
        response.raise_for_status()
        return response.json()
