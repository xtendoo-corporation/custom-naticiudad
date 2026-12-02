from odoo.addons.sale.tests.common import SaleCommon
from odoo.tests import tagged


@tagged("post_install", "-at_install")
class TestNoDescriptionReports(SaleCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product = cls.env["product.product"].create({
            "name": "Tarta Nata",
            "is_storable": True,
            "list_price": 10.0,
            "taxes_id": False,
            "description_sale": "DESCVENTA texto largo",
            "description_pickingout": "DESCALBARAN texto largo",
        })
        cls.env["stock.quant"]._update_available_quantity(
            cls.product, cls.env.ref("stock.stock_location_stock"), 10
        )
        cls.order = cls.env["sale.order"].create({
            "partner_id": cls.partner.id,
            "order_line": [(0, 0, {"product_id": cls.product.id, "product_uom_qty": 2})],
        })

    def _html(self, xmlid, records):
        content, _ = self.env["ir.actions.report"]._render_qweb_html(xmlid, records.ids)
        return content.decode()

    def test_sale_order(self):
        html = self._html("sale.action_report_saleorder", self.order)
        self.assertIn("Tarta Nata", html)
        self.assertNotIn("DESCVENTA", html)

    def test_delivery_and_invoice(self):
        self.order.action_confirm()
        picking = self.order.picking_ids
        picking.move_ids.quantity = 2
        picking.button_validate()
        for xmlid in ("stock.action_report_delivery", "stock.action_report_picking"):
            html = self._html(xmlid, picking)
            self.assertIn("Tarta Nata", html)
            self.assertNotIn("DESCALBARAN", html)
        invoice = self.order._create_invoices()
        invoice.action_post()
        html = self._html("account.account_invoices", invoice)
        self.assertIn("Tarta Nata", html)
        self.assertNotIn("DESCVENTA", html)
