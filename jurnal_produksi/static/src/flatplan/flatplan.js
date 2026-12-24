import { Component, onWillStart, useEffect, useRef, useState } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { browser } from "@web/core/browser/browser";
import { deserializeDate, formatDate } from "@web/core/l10n/dates";
import { Layout } from "@web/search/layout";
import { registry } from "@web/core/registry";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";
import { useService } from "@web/core/utils/hooks";
import { useSortable } from "@web/core/utils/sortable_owl";
import { drawPage, drawWhenVisible, openPdf } from "../pdf_pages";

/**
 * Susunan halaman satu edisi, dua halaman berhadapan seperti di meja tata letak.
 * Menyeret naskah mengubah urutannya, lalu server menghitung ulang semua nomor halaman.
 */
export class Flatplan extends Component {
    static template = "jurnal_produksi.Flatplan";
    static components = { Layout };
    static props = { ...standardActionServiceProps };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.board = useRef("board");
        this.index = useRef("index");
        this.stageLabels = {
            accepted: _t("Accepted"),
            copyedit: _t("Copyediting"),
            layout: _t("Layout"),
            proof: _t("Author Proof"),
            ready: _t("Ready"),
            published: _t("Published"),
        };
        this.state = useState({ data: null, size: parseInt(browser.localStorage.getItem("jurnal_flatplan_size")) || 118, picked: null, over: null, busy: false });
        onWillStart(() => this.load(this.props.action.params?.issue_id || this.props.resId));
        useSortable({
            ref: this.index,
            elements: ".o_index_row",
            handle: ".o_index_handle",
            enable: () => Boolean(this.state.data?.can_edit) && !this.state.busy,
            cursor: "grabbing",
            onDrop: ({ element, previous }) => this.moveAfter(parseInt(element.dataset.id), previous ? parseInt(previous.dataset.id) : null),
        });
        useEffect(
            () => this.drawThumbnails(),
            () => [this.state.data, this.state.size]
        );
    }

    async load(issueId) {
        if (!issueId) {
            // Tanpa edisi yang dipilih, buka edisi terdekat yang belum terbit
            [issueId] = await this.orm.search("jurnal.issue", [["state", "!=", "published"]], { order: "planned_date, id", limit: 1 });
        }
        if (issueId) {
            this.props.updateActionState?.({ resId: issueId });
            this.state.data = await this.orm.call("jurnal.issue", "get_flatplan_data", [[issueId]]);
        }
    }

    // ------------------------------------------------------------ halaman
    /** Daftar bentangan. Halaman genap selalu di kiri dan ganjil di kanan, seperti buku terbuka. */
    get spreads() {
        const { issue, articles } = this.state.data;
        const pages = new Map();
        for (const article of articles) {
            for (let number = article.first; number <= article.last; number++) {
                pages.set(number, { number, article, inside: number - article.first + 1 });
            }
        }
        const last = issue.start_page + issue.page_total - 1;
        const spreads = [];
        for (let left = issue.start_page - (issue.start_page % 2); left <= last; left += 2) {
            const cell = (number) => (number < issue.start_page || number > last ? null : pages.get(number) || { number });
            spreads.push({ key: left, left: cell(left), right: cell(left + 1) });
        }
        return spreads;
    }

    /** Percetakan melipat kertas menjadi 4 halaman, jadi sisanya perlu diisi halaman kosong. */
    get printNote() {
        const total = this.state.data.issue.page_total;
        const missing = (4 - (total % 4)) % 4;
        return missing ? _t("Add %s blank pages to fill the last sheet", missing) : _t("Fills whole sheets of 4 pages");
    }

    get publicationDate() {
        return formatDate(deserializeDate(this.state.data.issue.planned_date));
    }

    drawThumbnails() {
        if (!this.board.el || !this.state.data) {
            return;
        }
        return drawWhenVisible([...this.board.el.querySelectorAll("canvas[data-galley]")], async (canvas) => {
            try {
                const pdf = await openPdf(`/web/content/jurnal.galley/${canvas.dataset.galley}/pdf`);
                await drawPage(canvas, pdf, parseInt(canvas.dataset.page), this.state.size);
                canvas.classList.add("o_drawn");
            } catch {
                // Berkas belum bisa dibaca. Gambar kerangka halaman di bawah canvas tetap terlihat
            }
        });
    }

    setSize(ev) {
        this.state.size = parseInt(ev.target.value);
        browser.localStorage.setItem("jurnal_flatplan_size", this.state.size);
    }

    // ------------------------------------------------------------ urutan
    async moveAfter(id, previousId) {
        const order = this.state.data.articles.map((a) => a.id).filter((other) => other !== id);
        order.splice(previousId ? order.indexOf(previousId) + 1 : 0, 0, id);
        await this.saveOrder(order, id);
    }

    /** Tombol naik dan turun, untuk papan ketik dan layar sentuh. */
    async step(article, offset) {
        const order = this.state.data.articles.map((a) => a.id);
        const from = order.indexOf(article.id);
        order.splice(from, 1);
        order.splice(from + offset, 0, article.id);
        await this.saveOrder(order, article.id);
    }

    async saveOrder(order, picked) {
        const issueId = this.state.data.issue.id;
        this.state.busy = true;
        try {
            await this.orm.call("jurnal.issue", "reorder_articles", [[issueId], order]);
        } finally {
            this.state.busy = false;
            this.state.picked = picked;
            await this.load(issueId);
        }
    }

    onDragStart(ev, article) {
        this.dragged = article.id;
        this.state.picked = article.id;
        ev.dataTransfer.effectAllowed = "move";
        ev.dataTransfer.setData("text/plain", article.code);
    }

    onDragOver(ev, article) {
        if (this.dragged && article && article.id !== this.dragged) {
            ev.preventDefault();
            this.state.over = article.id;
        }
    }

    async onDrop(article) {
        const id = this.dragged;
        this.onDragEnd();
        if (id && article && article.id !== id) {
            const ids = this.state.data.articles.map((a) => a.id);
            // Ditarik ke kanan mendarat sesudah sasaran, ditarik ke kiri mendarat sebelum sasaran
            const forward = ids.indexOf(id) < ids.indexOf(article.id);
            await this.moveAfter(id, forward ? article.id : ids[ids.indexOf(article.id) - 1] || null);
        }
    }

    onDragEnd() {
        this.dragged = null;
        this.state.over = null;
    }

    // ------------------------------------------------------------ navigasi
    pick(article) {
        this.state.picked = this.state.picked === article.id ? null : article.id;
        if (this.state.picked) {
            const smooth = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
            this.board.el.querySelector(`[data-first="${article.id}"]`)?.scrollIntoView({ block: "center", behavior: smooth ? "smooth" : "auto" });
        }
    }

    openArticle(id) {
        this.action.doAction({ type: "ir.actions.act_window", res_model: "jurnal.article", res_id: id, views: [[false, "form"]] });
    }

    openIssue() {
        this.action.doAction({ type: "ir.actions.act_window", res_model: "jurnal.issue", res_id: this.state.data.issue.id, views: [[false, "form"]] });
    }

    openIssues() {
        this.action.doAction("jurnal_base.action_jurnal_issue");
    }
}

registry.category("actions").add("jurnal_produksi.flatplan", Flatplan);
