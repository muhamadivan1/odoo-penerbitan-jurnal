import { Component, onWillStart, onWillUnmount, useEffect, useRef, useState } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { deserializeDate } from "@web/core/l10n/dates";
import { Layout } from "@web/search/layout";
import { loadBundle } from "@web/core/assets";
import { registry } from "@web/core/registry";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";
import { user } from "@web/core/user";
import { useService } from "@web/core/utils/hooks";

export class JournalHome extends Component {
    static template = "jurnal_beranda.Home";
    static components = { Layout };
    static props = { ...standardActionServiceProps };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.canvas = useRef("chart");
        this.state = useState({ data: null });
        this.stageLabels = { accepted: _t("Accepted"), copyedit: _t("Copyediting"), layout: _t("Layout"), proof: _t("Author Proof"), ready: _t("Ready") };
        this.kindLabels = { copyedit: _t("Copyediting"), layout: _t("Layout"), proof: _t("Proofreading") };
        this.alertText = {
            late: _t("jobs past their deadline"),
            corrections: _t("articles with author corrections"),
            silent: _t("proofs without an answer from the author"),
            unassigned: _t("jobs without a person"),
            no_issue: _t("articles without an issue"),
            unpaid: _t("nearly finished articles with an unpaid fee"),
        };
        this.apps = [
            { key: "work", name: _t("My Work"), action: "jurnal_produksi.action_jurnal_job_mine" },
            { key: "articles", name: _t("Articles"), action: "jurnal_base.action_jurnal_article" },
            { key: "issues", name: _t("Issues"), action: "jurnal_base.action_jurnal_issue" },
            { key: "flatplan", name: _t("Flatplan"), action: "jurnal_produksi.action_jurnal_flatplan" },
            { key: "timeline", name: _t("Team Timeline"), action: "jurnal_produksi.action_jurnal_timeline" },
            { key: "proofs", name: _t("Proofs"), action: "jurnal_produksi.action_jurnal_galley" },
            { key: "apc", name: _t("Publication Fees"), action: "jurnal_keuangan.action_jurnal_apc" },
            { key: "fees", name: _t("Team Fees"), action: "jurnal_keuangan.action_jurnal_fee" },
            { key: "journals", name: _t("Journals"), action: "jurnal_base.action_jurnal_journal", manager: true },
        ];
        onWillStart(() => Promise.all([loadBundle("web.chartjs_lib"), this.load()]));
        useEffect(
            () => this.renderChart(),
            () => [this.state.data]
        );
        onWillUnmount(() => this.chart?.destroy());
    }

    async load(issueId = false) {
        this.state.data = await this.orm.call("jurnal.home", "get_data", [issueId]);
    }

    // ------------------------------------------------------------ teks
    date(value, format = "d LLLL yyyy") {
        return deserializeDate(value).setLocale(user.lang).toFormat(format);
    }

    /** Kalimat pendek tentang tenggat, misalnya "besok" atau "3 hari lagi", dari peramban sesuai bahasa pengguna. */
    relative(days) {
        return new Intl.RelativeTimeFormat(user.lang, { numeric: "auto" }).format(days, "day");
    }

    number(value) {
        return new Intl.NumberFormat(user.lang).format(value);
    }

    get visibleApps() {
        return this.apps.filter((app) => !app.manager || this.state.data.is_manager);
    }

    /** Satu kotak kecil per halaman, dikelompokkan per naskah. */
    get ribbon() {
        return this.state.data.issue.articles.map((article) => ({ ...article, sheets: [...Array(article.pages).keys()] }));
    }

    get stageCounts() {
        const counts = {};
        for (const { stage } of this.state.data.issue.articles) {
            counts[stage] = (counts[stage] || 0) + 1;
        }
        return Object.keys(this.stageLabels)
            .filter((stage) => counts[stage])
            .map((stage) => ({ stage, label: this.stageLabels[stage], count: counts[stage] }));
    }

    /** Batang paling panjang mewakili antrean terpanjang, minimal lima hari supaya beban ringan tidak tampak penuh. */
    get longestQueue() {
        return Math.max(5, ...this.state.data.team.map((person) => person.days));
    }

    get finishedPages() {
        return Object.values(this.state.data.weekly.series).flat().reduce((sum, value) => sum + value, 0);
    }

    // ------------------------------------------------------------ grafik
    renderChart() {
        this.chart?.destroy();
        if (!this.canvas.el) {
            return;
        }
        const { weeks, series } = this.state.data.weekly;
        const style = getComputedStyle(this.canvas.el);
        const color = (name) => style.getPropertyValue(`--jurnal-${name}`).trim();
        const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        // eslint-disable-next-line no-undef
        this.chart = new Chart(this.canvas.el, {
            type: "bar",
            data: {
                labels: weeks.map((week) => this.date(week, "d LLL")),
                datasets: Object.entries(series).map(([kind, data]) => ({ label: this.kindLabels[kind], data, backgroundColor: color(kind), borderColor: "#fff", borderWidth: { top: 2 }, maxBarThickness: 34 })),
            },
            options: {
                animation: reduce ? false : { duration: 400 },
                maintainAspectRatio: false,
                interaction: { mode: "index", intersect: false },
                scales: {
                    x: { stacked: true, grid: { display: false }, ticks: { color: color("muted") } },
                    y: { stacked: true, beginAtZero: true, border: { display: false }, grid: { color: "#e3e8ee" }, ticks: { precision: 0, color: color("muted") } },
                },
                plugins: { legend: { position: "bottom", labels: { boxWidth: 12, boxHeight: 12, color: color("ink") } } },
            },
        });
    }

    // ------------------------------------------------------------ navigasi
    openApp(app) {
        this.action.doAction(app.action);
    }

    openFlatplan() {
        this.action.doAction("jurnal_produksi.action_jurnal_flatplan", { props: { resId: this.state.data.issue.id } });
    }

    openArticle(id) {
        this.action.doAction({ type: "ir.actions.act_window", res_model: "jurnal.article", res_id: id, views: [[false, "form"]] });
    }

    openAlert(alert) {
        this.action.doAction({ type: "ir.actions.act_window", name: _t("Needs attention"), res_model: alert.model, views: [[false, "list"], [false, "form"]], domain: alert.domain });
    }

    async startJob(job) {
        await this.orm.call("jurnal.job", "action_start", [[job.id]]);
        await this.load(this.state.data.issue?.id);
    }
}

registry.category("actions").add("jurnal_beranda.home", JournalHome);
