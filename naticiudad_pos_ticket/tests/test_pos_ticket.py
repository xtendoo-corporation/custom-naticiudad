from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestPosOrderTicket(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.tax = cls.env["account.tax"].create({
            "name": "IVA 21% ticket", "amount": 21.0, "amount_type": "percent",
            "type_tax_use": "sale", "price_include_override": "tax_included",
        })
        cls.product = cls.env["product.product"].create({
            "name": "Camisa ticket", "list_price": 121.0, "taxes_id": [(6, 0, cls.tax.ids)],
        })
        cls.config = cls.env["pos.config"].create({
            "name": "TPV ticket", "receipt_footer": "PIE-PERSONALIZADO",
        })
        cls.config.open_ui()
        cls.session = cls.config.current_session_id
        cls.order = cls.env["pos.order"].create({
            "session_id": cls.session.id,
            "config_id": cls.config.id,
            "company_id": cls.company.id,
            "pricelist_id": cls.config.pricelist_id.id,
            "partner_id": cls.env["res.partner"].create({"name": "Cliente ticket", "vat": "ESB12345674"}).id,
            "amount_tax": 21.0,
            "amount_total": 121.0,
            "amount_paid": 0.0,
            "amount_return": 0.0,
            "lines": [(0, 0, {
                "product_id": cls.product.id,
                "full_product_name": "Camisa ticket",
                "qty": 1,
                "price_unit": 121.0,
                "tax_ids": [(6, 0, cls.tax.ids)],
                "price_subtotal": 100.0,
                "price_subtotal_incl": 121.0,
            })],
        })

    def test_tax_lines_are_computed_from_order_lines(self):
        taxes = self.order._get_ticket_tax_lines()
        self.assertEqual(len(taxes), 1)
        self.assertAlmostEqual(taxes[0]["base"], 100.0, places=2)
        self.assertAlmostEqual(taxes[0]["amount"], 21.0, places=2)

    def test_ticket_html_has_the_expected_blocks(self):
        html, _ = self.env["ir.actions.report"]._render_qweb_html(
            "naticiudad_pos_ticket.report_pos_order_ticket", self.order.ids
        )
        html = html.decode()
        for text in (
            self.company.name, "FACTURA SIMPLIFICADA", "Cliente ticket", "Camisa ticket",
            "TOTAL", "Impuesto", "PIE-PERSONALIZADO", "Gracias por su visita",
        ):
            self.assertIn(text, html)

    def test_report_is_printable_with_qz_tray_on_80mm(self):
        report = self.env.ref("naticiudad_pos_ticket.action_report_pos_order_ticket")
        self.assertEqual(report.report_type, "qweb-pdf")
        self.assertEqual(report.paperformat_id.page_width, 80)

    def test_pos_bundle_ships_the_print_override(self):
        """El TPV carga el desvío de impresión (sin él seguiría el recibo estándar)."""
        bundle = self.env["ir.qweb"]._get_asset_bundle(
            "point_of_sale.assets_prod", css=False, js=True
        )
        paths = [asset.url for asset in bundle.javascripts]
        self.assertIn(
            "/naticiudad_pos_ticket/static/src/js/pos_ticket_qztray.js", paths
        )

    def test_report_prints_directly_when_a_qz_tray_printer_is_assigned(self):
        report = self.env.ref("naticiudad_pos_ticket.action_report_pos_order_ticket")
        # Sin impresora asignada el TPV imprime el recibo estándar.
        self.assertNotEqual(
            self.env["ir.actions.report"].print_action_for_report_name(report.report_name)["action"],
            "server",
        )
        printer = self.env["printing.printer"].create(
            {"name": "Ticket QZ", "system_name": "Ticket QZ", "backend": "qztray"}
        )
        self.env["printing.report.xml.action"].create({
            "report_id": report.id, "user_id": self.env.user.id,
            "action": "server", "printer_id": printer.id,
        })
        action = self.env["ir.actions.report"].print_action_for_report_name(report.report_name)
        self.assertEqual(action["action"], "server")
        self.assertEqual(action["backend"], "qztray")
        data = report.get_qz_tray_data([self.order.id], "pdf", report.report_name)
        self.assertEqual(data[0]["format"], "pdf")
