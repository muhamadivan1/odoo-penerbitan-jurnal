import { Component, onWillStart, onWillUpdateProps, useEffect, useRef, useState } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { useService } from "@web/core/utils/hooks";
import { drawPage, drawWhenVisible, openPdf } from "../pdf_pages";

/** Bukti cetak dengan koreksi penulis menempel tepat di tempatnya. Dipakai layout editor saat memperbaiki. */
export class ProofField extends Component {
    static template = "jurnal_produksi.ProofField";
    static props = { ...standardFieldProps };

    setup() {
        this.orm = useService("orm");
        this.root = useRef("root");
        this.state = useState({ marks: [], active: null, error: false });
        this.labels = { open: _t("Open"), fixed: _t("Fixed"), declined: _t("Declined") };
        onWillStart(() => this.load(this.props));
        onWillUpdateProps((props) => this.load(props));
        useEffect(
            () =>
                drawWhenVisible([...(this.root.el?.querySelectorAll("canvas") || [])], async (canvas) => {
                    try {
                        await drawPage(canvas, await openPdf(this.url), parseInt(canvas.dataset.page), canvas.parentElement.clientWidth);
                    } catch {
                        this.state.error = true;
                    }
                }),
            () => [this.props.record.resId]
        );
    }

    get url() {
        return `/web/content/jurnal.galley/${this.props.record.resId}/pdf`;
    }

    get pages() {
        return [...Array(this.props.record.data.page_count || 0).keys()].map((index) => index + 1);
    }

    async load({ record }) {
        this.state.marks = record.resId ? await this.orm.searchRead("jurnal.mark", [["galley_id", "=", record.resId]], ["page", "x", "y", "body", "state", "partner_id"]) : [];
    }

    async fix(mark) {
        await this.orm.call("jurnal.mark", "action_fixed", [[mark.id]]);
        await this.props.record.load();
    }

    show(mark) {
        this.state.active = mark.id;
        this.root.el.querySelector(`[data-pin="${mark.id}"]`)?.scrollIntoView({ block: "center" });
    }
}

registry.category("fields").add("jurnal_proof", { component: ProofField, supportedTypes: ["binary"], fieldDependencies: [{ name: "page_count", type: "integer" }] });
