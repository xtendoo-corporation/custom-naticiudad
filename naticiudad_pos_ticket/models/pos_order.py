from odoo import models


class PosOrder(models.Model):
    _inherit = "pos.order"

    def _get_ticket_tax_lines(self):
        """Desglose de impuestos del ticket: [{name, base, amount}] por impuesto.

        Se calcula desde las líneas (no depende de que el pedido esté facturado).
        """
        self.ensure_one()
        grouped = {}
        for line in self.lines:
            taxes = line.tax_ids_after_fiscal_position
            price = line.price_unit * (1 - (line.discount or 0.0) / 100.0)
            result = taxes.compute_all(
                price,
                self.currency_id,
                line.qty,
                product=line.product_id,
                partner=self.partner_id,
            )
            for tax in result["taxes"]:
                item = grouped.setdefault(
                    tax["id"], {"name": tax["name"], "base": 0.0, "amount": 0.0}
                )
                item["base"] += tax["base"]
                item["amount"] += tax["amount"]
        return list(grouped.values())

    def _get_ticket_payment_names(self):
        self.ensure_one()
        return [
            payment.payment_method_id.name
            for payment in self.payment_ids
            if payment.payment_method_id
        ]
