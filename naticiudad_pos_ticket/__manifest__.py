{
    "name": "Naticiudad - Ticket TPV para QZ Tray",
    "summary": "Informe de ticket 80 mm del TPV (factura simplificada) para imprimir con QZ Tray",
    "version": "19.0.1.0.0",
    "category": "Point of Sale",
    "author": "Xtendoo",
    "license": "AGPL-3",
    "depends": ["point_of_sale", "base_report_to_printer_qztray"],
    "data": [
        "data/report_paperformat.xml",
        "report/pos_order_ticket_report.xml",
    ],
    "assets": {
        "point_of_sale._assets_pos": [
            "naticiudad_pos_ticket/static/src/js/pos_ticket_qztray.js",
        ],
    },
    "installable": True,
}
