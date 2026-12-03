from lxml import etree

from odoo.tests import Form, TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestPurchaseCreateBillButton(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Proveedor prueba"})
        cls.product = cls.env["product.product"].create({
            "name": "Tela", "type": "consu", "standard_price": 5.0,
        })
        cls.order = cls.env["purchase.order"].create({
            "partner_id": cls.partner.id,
            "order_line": [(0, 0, {
                "product_id": cls.product.id, "product_qty": 3, "price_unit": 5.0,
            })],
        })
        cls.order.button_confirm()

    def _button(self):
        arch = self.env["purchase.order"].get_view(
            self.env.ref("purchase.purchase_order_form").id
        )["arch"]
        tree = etree.fromstring(arch)
        buttons = tree.xpath(
            "//header/button[@name='action_create_invoice']"
        )
        self.assertEqual(len(buttons), 1)
        return buttons[0], tree

    def test_button_sits_right_after_the_bill_uploader(self):
        button, tree = self._button()
        previous = button.getprevious()
        self.assertEqual(previous.tag, "widget")
        self.assertEqual(previous.get("name"), "purchase_file_uploader")

    def test_button_creates_bill_for_received_order(self):
        # El producto es de política «recibido»: sin recepción no hay nada que facturar.
        self.order.order_line.qty_received = 3
        self.assertEqual(self.order.invoice_status, "to invoice")
        action = self.order.action_create_invoice()
        self.assertEqual(len(self.order.invoice_ids), 1)
        self.assertEqual(self.order.invoice_ids.state, "draft")
        self.assertEqual(action["res_model"], "account.move")
