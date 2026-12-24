import { loadPDFJSAssets } from "@web/core/utils/pdfjs";

const opened = new Map();

/** Buka PDF sekali saja, lalu pakai ulang selama halaman belum dimuat ulang. */
export function openPdf(url) {
    if (!opened.has(url)) {
        const promise = loadPDFJSAssets().then(() => {
            globalThis.pdfjsLib.GlobalWorkerOptions.workerSrc = "/web/static/lib/pdfjs/build/pdf.worker.js";
            return globalThis.pdfjsLib.getDocument(url).promise;
        });
        promise.catch(() => opened.delete(url)); // gagal karena jaringan boleh dicoba lagi
        opened.set(url, promise);
    }
    return opened.get(url);
}

/** Gambar satu halaman ke canvas selebar `width` piksel CSS, tetap tajam di layar beresolusi tinggi. */
export async function drawPage(canvas, pdf, number, width) {
    const page = await pdf.getPage(number);
    const density = Math.min(window.devicePixelRatio || 1, 2);
    const viewport = page.getViewport({ scale: (width / page.getViewport({ scale: 1 }).width) * density });
    canvas.width = Math.round(viewport.width);
    canvas.height = Math.round(viewport.height);
    await page.render({ canvasContext: canvas.getContext("2d"), viewport }).promise;
}

/** Jalankan `draw(element)` satu kali saat elemen mendekati layar. Kembalikan fungsi untuk berhenti mengamati. */
export function drawWhenVisible(elements, draw) {
    const observer = new IntersectionObserver(
        (entries) => {
            for (const entry of entries.filter((e) => e.isIntersecting)) {
                observer.unobserve(entry.target);
                draw(entry.target);
            }
        },
        { rootMargin: "300px" }
    );
    elements.forEach((element) => observer.observe(element));
    return () => observer.disconnect();
}
