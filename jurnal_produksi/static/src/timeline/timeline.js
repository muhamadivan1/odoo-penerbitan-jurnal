import { Component, onWillStart, useRef, useState } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { deserializeDate, serializeDate } from "@web/core/l10n/dates";
import { Layout } from "@web/search/layout";
import { registry } from "@web/core/registry";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";
import { user } from "@web/core/user";
import { useService } from "@web/core/utils/hooks";

const { DateTime } = luxon;
const LANE = 40; // tinggi satu baris pekerjaan, sama dengan --lane di timeline.scss

/** Linimasa tim. Odoo Community tidak punya tampilan Gantt, jadi layar ini dibuat sendiri dengan OWL. */
export class Timeline extends Component {
    static template = "jurnal_produksi.Timeline";
    static components = { Layout };
    static props = { ...standardActionServiceProps };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.grid = useRef("grid");
        this.kindLabels = { copyedit: _t("Copyediting"), layout: _t("Layout"), proof: _t("Proofreading") };
        this.state = useState({ data: null, start: DateTime.local().startOf("week"), days: 21, drag: null });
        onWillStart(() => this.load());
    }

    async load() {
        this.state.data = await this.orm.call("jurnal.job", "get_timeline_data", [serializeDate(this.state.start), this.state.days]);
    }

    // ------------------------------------------------------------ waktu
    get days() {
        return this.state.data.days.map(({ date, off }) => {
            const day = deserializeDate(date).setLocale(user.lang);
            return { key: date, off, today: date === this.state.data.today, number: day.day, name: day.toFormat("ccc"), month: day.day === 1 || date === this.state.data.days[0].date ? day.toFormat("LLLL yyyy") : "" };
        });
    }

    number(value) {
        return new Intl.NumberFormat(user.lang).format(value);
    }

    offset(date) {
        return Math.round(deserializeDate(date).diff(this.state.start, "days").days);
    }

    async move(days) {
        this.state.start = days ? this.state.start.plus({ days }) : DateTime.local().startOf("week");
        await this.load();
    }

    async setDays(ev) {
        this.state.days = parseInt(ev.target.value);
        await this.load();
    }

    // ------------------------------------------------------------ baris
    /** Pekerjaan yang bertumpuk pada orang yang sama turun ke baris berikutnya, jadi bentrok langsung terlihat. */
    get rows() {
        const people = [...this.state.data.members];
        if (this.state.data.jobs.some((job) => !job.user_id)) {
            people.push({ id: false, name: _t("Not assigned"), kinds: [], open_pages: 0, load_days: 0 });
        }
        return people.map((person) => {
            const lanes = [];
            const jobs = this.state.data.jobs
                .filter((job) => job.user_id === person.id)
                .sort((a, b) => a.start.localeCompare(b.start) || a.id - b.id)
                .map((job) => {
                    const from = this.offset(job.start);
                    const to = this.offset(job.end);
                    let lane = lanes.findIndex((end) => end < from);
                    lane = lane < 0 ? lanes.length : lane;
                    lanes[lane] = to;
                    return { ...job, from: Math.max(from, 0), to: Math.min(to, this.state.days - 1), cut: from < 0, lane };
                });
            return { ...person, jobs, height: Math.max(lanes.length, 1) * LANE + 12, clash: jobs.some((j) => j.lane && j.state !== "done") };
        });
    }

    style(job) {
        const { drag } = this.state;
        const active = drag?.id === job.id;
        const from = active ? job.from + drag.shift : job.from;
        const to = active ? job.to + drag.shift + drag.grow : job.to;
        const day = 100 / this.state.days;
        return `left: ${from * day}%; width: ${(to - from + 1) * day}%; top: ${job.lane * LANE + 6}px; transform: translateY(${active ? drag.dy : 0}px)`;
    }

    tooltip(job) {
        return `${job.code} ${job.title}\n${this.kindLabels[job.kind]}, ${_t("%s pages", job.pages)}`;
    }

    // ------------------------------------------------------------ seret
    onPointerDown(ev, job, resize) {
        if (!this.state.data.can_plan || job.state === "done" || ev.button) {
            return;
        }
        ev.preventDefault();
        const bar = ev.currentTarget.closest(".o_job");
        bar.setPointerCapture(ev.pointerId);
        const width = this.grid.el.querySelector(".o_track").getBoundingClientRect().width / this.state.days;
        const origin = { x: ev.clientX, y: ev.clientY };
        this.state.drag = { id: job.id, shift: 0, grow: 0, dy: 0, moved: false };
        const onMove = (move) => {
            const steps = Math.round((move.clientX - origin.x) / width);
            const { drag } = this.state;
            drag.moved ||= Math.abs(move.clientX - origin.x) + Math.abs(move.clientY - origin.y) > 5;
            if (resize) {
                drag.grow = Math.max(steps, job.from - job.to);
            } else {
                drag.shift = steps;
                drag.dy = move.clientY - origin.y;
            }
        };
        const finish = async (up) => {
            bar.removeEventListener("pointermove", onMove);
            bar.removeEventListener("pointerup", finish);
            bar.removeEventListener("pointercancel", finish);
            const { shift, grow, moved } = this.state.drag;
            const rowUnder = document.elementsFromPoint(up.clientX, up.clientY).find((el) => el.classList?.contains("o_track"));
            this.state.drag = null;
            this.justDragged = moved;
            if (up.type === "pointercancel" || !moved) {
                return;
            }
            const userId = !resize && rowUnder ? parseInt(rowUnder.dataset.user) || false : job.user_id;
            if (shift || grow || userId !== job.user_id) {
                await this.save(job, userId, { start: shift, end: shift + grow });
            }
        };
        bar.addEventListener("pointermove", onMove);
        bar.addEventListener("pointerup", finish);
        bar.addEventListener("pointercancel", finish);
    }

    async save(job, userId, { start, end }) {
        const date = (value, days) => serializeDate(deserializeDate(value).plus({ days }));
        try {
            await this.orm.call("jurnal.job", "reschedule", [[job.id], userId, date(job.start, start), date(job.end, end)]);
            const owner = this.state.data.members.find((m) => m.id === userId)?.name || _t("Not assigned");
            this.notification.add(_t("%(job)s: %(user)s, until %(date)s", { job: job.code, user: owner, date: deserializeDate(date(job.end, end)).setLocale(user.lang).toFormat("d LLL") }), { type: "success" });
        } finally {
            await this.load();
        }
    }

    /** Panah kiri dan kanan menggeser satu hari, untuk pengguna papan ketik. */
    async onKeydown(ev, job) {
        const step = { ArrowLeft: -1, ArrowRight: 1 }[ev.key];
        if (step && this.state.data.can_plan && job.state !== "done") {
            ev.preventDefault();
            await this.save(job, job.user_id, { start: step, end: step });
        } else if (ev.key === "Enter") {
            this.openArticle(job);
        }
    }

    openArticle(job) {
        if (this.justDragged) {
            this.justDragged = false;
            return;
        }
        this.action.doAction({ type: "ir.actions.act_window", res_model: "jurnal.article", res_id: job.article_id, views: [[false, "form"]] });
    }
}

registry.category("actions").add("jurnal_produksi.timeline", Timeline);
