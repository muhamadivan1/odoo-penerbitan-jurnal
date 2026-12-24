import { _t } from "@web/core/l10n/translation";
import { Interaction } from "@web/public/interaction";
import { registry } from "@web/core/registry";
import { rpc } from "@web/core/network/rpc";
import { drawPage, drawWhenVisible, openPdf } from "@jurnal_produksi/pdf_pages";

/** Halaman bukti cetak untuk penulis. Klik di halaman menaruh tanda koreksi tepat di titik itu. */
export class AuthorProof extends Interaction {
    static selector = ".o_author_proof";
    dynamicContent = {
        ".o_proof_page": { "t-on-click": this.onPageClick },
    };

    setup() {
        const { galley, token, open } = this.el.dataset;
        this.base = `/my/proofs/${galley}`;
        this.token = token;
        this.isOpen = Boolean(open);
        this.marks = [];
        this.draft = null;
    }

    async willStart() {
        this.marks = await rpc(`${this.base}/marks`, { access_token: this.token });
    }

    start() {
        this.el.classList.toggle("o_can_mark", this.isOpen);
        const stop = drawWhenVisible([...this.el.querySelectorAll("canvas")], async (canvas) => {
            try {
                const pdf = await openPdf(`${this.base}/pdf?access_token=${encodeURIComponent(this.token)}`);
                await drawPage(canvas, pdf, parseInt(canvas.dataset.page), canvas.parentElement.clientWidth);
            } catch {
                this.el.querySelector(".o_proof_error").classList.remove("d-none");
            }
        });
        this.registerCleanup(stop);
        this.render();
    }

    /** Teks penulis selalu dipasang lewat textContent, jadi tidak pernah dibaca sebagai HTML. */
    render() {
        this.el.querySelectorAll(".o_pin, .o_mark_form").forEach((el) => el.remove());
        const list = this.el.querySelector(".o_proof_marks");
        list.replaceChildren();
        this.marks.forEach((mark, index) => {
            const page = this.el.querySelector(`.o_proof_page[data-page="${mark.page}"]`);
            const pin = document.createElement("button");
            pin.type = "button";
            pin.className = `o_pin ${mark.state === "open" ? "" : "o_pin_done"}`;
            pin.textContent = index + 1;
            pin.title = mark.body;
            pin.style.left = `${mark.x * 100}%`;
            pin.style.top = `${mark.y * 100}%`;
            pin.addEventListener("click", (ev) => {
                ev.stopPropagation();
                list.children[index].scrollIntoView({ block: "nearest" });
                this.activate(mark.id);
            });
            pin.dataset.mark = mark.id;
            page?.append(pin);
            list.append(this.makeRow(mark));
        });
        const count = this.marks.length;
        this.el.querySelector(".o_no_marks").classList.toggle("d-none", count > 0);
        // Tombol mengikuti keadaan: ada koreksi berarti dikirim, tanpa koreksi berarti disetujui
        this.el.querySelector(".o_approve")?.classList.toggle("d-none", count > 0);
        const send = this.el.querySelector(".o_send");
        send?.classList.toggle("btn-primary", count > 0);
        send?.classList.toggle("btn-secondary", !count);
    }

    makeRow(mark) {
        const row = document.createElement("li");
        row.dataset.mark = mark.id;
        const text = document.createElement("button");
        text.type = "button";
        text.className = "o_mark_text";
        const page = document.createElement("strong");
        page.textContent = _t("p. %s", mark.page);
        text.append(page, ` ${mark.body}`);
        text.addEventListener("click", () => {
            this.activate(mark.id);
            this.el.querySelector(`.o_pin[data-mark="${mark.id}"]`)?.scrollIntoView({ block: "center" });
        });
        row.append(text);
        if (mark.answer) {
            const answer = document.createElement("p");
            answer.className = "small text-muted mb-0";
            answer.textContent = _t("Editor: %s", mark.answer);
            row.append(answer);
        }
        if (this.isOpen) {
            const remove = document.createElement("button");
            remove.type = "button";
            remove.className = "btn btn-link btn-sm p-0";
            remove.textContent = _t("Remove");
            remove.addEventListener("click", () => this.save({ remove: mark.id }));
            row.append(remove);
        }
        return row;
    }

    activate(id) {
        this.el.querySelectorAll("[data-mark]").forEach((el) => el.classList.toggle(el.matches(".o_pin") ? "o_pin_active" : "o_active", parseInt(el.dataset.mark) === id));
    }

    onPageClick(ev) {
        if (!this.isOpen || ev.target.closest(".o_mark_form, .o_pin")) {
            return;
        }
        const page = ev.currentTarget;
        const box = page.getBoundingClientRect();
        this.el.querySelector(".o_mark_form")?.remove();
        const position = { page: parseInt(page.dataset.page), x: (ev.clientX - box.left) / box.width, y: (ev.clientY - box.top) / box.height };
        page.append(this.makeForm(position));
        page.querySelector(".o_mark_form textarea").focus({ preventScroll: true });
    }

    makeForm(position) {
        const form = document.createElement("form");
        form.className = "o_mark_form";
        // Kotak isian dibuka ke arah tengah halaman supaya tidak keluar layar
        form.style.left = `${Math.min(position.x, 0.55) * 100}%`;
        form.style.top = `${position.y * 100}%`;
        const area = document.createElement("textarea");
        area.className = "form-control";
        area.rows = 3;
        area.maxLength = 2000;
        area.required = true;
        area.placeholder = _t("What should change here?");
        area.setAttribute("aria-label", _t("Correction"));
        const save = document.createElement("button");
        save.className = "btn btn-primary btn-sm";
        save.textContent = _t("Add Correction");
        const cancel = document.createElement("button");
        cancel.type = "button";
        cancel.className = "btn btn-link btn-sm";
        cancel.textContent = _t("Cancel");
        cancel.addEventListener("click", () => form.remove());
        form.append(area, save, cancel);
        form.addEventListener("keydown", (ev) => ev.key === "Escape" && form.remove());
        form.addEventListener("submit", (ev) => {
            ev.preventDefault();
            save.disabled = true;
            this.save({ add: { ...position, body: area.value } });
        });
        return form;
    }

    async save(change) {
        try {
            this.marks = await this.waitFor(rpc(`${this.base}/marks`, { access_token: this.token, ...change }));
            this.render();
        } catch (error) {
            this.services.notification.add(error.data?.message || _t("The correction was not saved. Try again."), { type: "danger" });
            this.el.querySelector(".o_mark_form button")?.removeAttribute("disabled");
        }
    }
}

registry.category("public.interactions").add("jurnal_portal_penulis.author_proof", AuthorProof);
