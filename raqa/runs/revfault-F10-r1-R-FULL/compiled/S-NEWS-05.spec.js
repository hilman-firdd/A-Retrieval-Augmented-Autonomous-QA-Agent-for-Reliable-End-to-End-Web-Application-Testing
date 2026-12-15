// @ts-check
// DIHASILKAN OLEH RAQA dari run yang sudah diverifikasi. Jangan diedit manual; kompilasi ulang bila perlu.
const { test, expect } = require("../../../../src/fixtures");

test("S-NEWS-05 Opening an article from the list shows consistent data.", { tag: ["@raqa"] }, async ({ page }) => {
    await page.goto("/portal/berita");
    await expect(page.getByRole("link", { name: new RegExp("^[\\s\\uE000-\\uF8FF]*1 Mu’allimin yang akan melaksanakan Jaulah dakwah di daerah Lampung, PC Muara Sungkai dan Anak Tuha[\\s\\uE000-\\uF8FF]*$") })).toHaveAttribute("href", new RegExp("http://127\\.0\\.0\\.1:8000/portal/1-muallimin-yang-akan-melaksanakan-jaulah-dakwah-di-daerah-lampung-pc-muara-sungkai-dan-anak-tuha"));
});
