/** @odoo-module **/

/* global qz */

import { _t } from "@web/core/l10n/translation";
import { loadJS } from "@web/core/assets";
import { patch } from "@web/core/utils/patch";
import { PosStore } from "@point_of_sale/app/services/pos_store";

const QZ_LIB = "/base_report_to_printer_qztray/static/src/lib/qz-tray.js";
const REPORT_NAME = "naticiudad_pos_ticket.report_pos_order_ticket";
let qzSecurityConfigured = false;

function configureQzSecurity() {
    if (qzSecurityConfigured) {
        return;
    }
    qz.security.setCertificatePromise((resolve, reject) => {
        fetch("/qz-certificate", { cache: "no-store", headers: { "Content-Type": "text/plain" } })
            .then((response) => response.text().then((text) => (response.ok ? resolve(text) : reject(text))))
            .catch(reject);
    });
    qz.security.setSignatureAlgorithm("SHA512");
    qz.security.setSignaturePromise((toSign) => (resolve, reject) => {
        fetch(`/qz-sign-message?request=${toSign}`, {
            cache: "no-store",
            headers: { "Content-Type": "text/plain" },
        })
            .then((response) => response.text().then((text) => (response.ok ? resolve(text) : reject(text))))
            .catch(reject);
    });
    qzSecurityConfigured = true;
}

/**
 * El TPV imprime el pedido con el informe «Ticket TPV 80mm» a través de QZ Tray
 * cuando ese informe tiene una impresora QZ Tray asignada. En cualquier otro
 * caso (sin QZ, sin impresora asignada, pedido sin sincronizar o error) se
 * imprime con el recibo estándar, de modo que nunca se pierde un ticket.
 */
patch(PosStore.prototype, {
    async printReceipt({ basic = false, order = this.getOrder(), printBillActionTriggered = false } = {}) {
        if (!basic && !printBillActionTriggered && order?.isSynced) {
            try {
                if (await this._printTicketWithQzTray(order)) {
                    await this._countTicketPrint(order);
                    return true;
                }
            } catch (error) {
                console.warn("[naticiudad_pos_ticket] Falló QZ Tray, se usa el recibo estándar.", error);
                this.notification.add(
                    _t("No se pudo imprimir con QZ Tray; se usa el recibo estándar."),
                    { type: "warning" }
                );
            }
        }
        return super.printReceipt(...arguments);
    },

    async _printTicketWithQzTray(order) {
        const printAction = await this.data.call(
            "ir.actions.report",
            "print_action_for_report_name",
            [REPORT_NAME],
            { context: { skip_printer_exception: true } }
        );
        if (!printAction || printAction.action !== "server" || printAction.backend !== "qztray") {
            return false;
        }
        const data = await this.data.call(
            "ir.actions.report",
            "get_qz_tray_data",
            [[printAction.id], [order.id], "pdf", REPORT_NAME],
            { data: {}, context: { active_id: order.id, active_ids: [order.id], active_model: "pos.order" } }
        );
        let printerName = printAction.printer_name;
        let host = null;
        if (printerName.includes("\\")) {
            [host, printerName] = printerName.split("\\");
        }
        // El TPV no pasa por web.layout, donde el módulo OCA inyecta la librería.
        if (!window.qz) {
            await loadJS(QZ_LIB);
        }
        configureQzSecurity();
        if (!qz.websocket.isActive()) {
            await (host ? qz.websocket.connect({ host }) : qz.websocket.connect());
        }
        const printer = await qz.printers.find(printerName);
        await qz.print(qz.configs.create(printer), data);
        return true;
    },

    async _countTicketPrint(order) {
        const count = order.nb_print ? order.nb_print + 1 : 1;
        if (order.isSynced) {
            const wasDirty = order.isDirty();
            await this.data.write("pos.order", [order.id], { nb_print: count });
            if (!wasDirty) {
                order._dirty = false;
            }
        } else {
            order.nb_print = count;
        }
    },
});
