// @ts-check
// DIHASILKAN OLEH RAQA dari run yang sudah diverifikasi. Jangan diedit manual; kompilasi ulang bila perlu.
const { test, expect } = require("../../../../src/fixtures");

test("S-NEWS-05 Opening an article from the list shows consistent data.", { tag: ["@raqa"] }, async ({ page }) => {
    await page.goto("/portal/berita");
    await expect(page.getByRole("link", { name: new RegExp("^[\\s\\uE000-\\uF8FF]*Jangan-Jangan Negeri Ini Terlalu Pintar, hingga Lupa Menjadi Benar[\\s\\uE000-\\uF8FF]*$") })).toHaveAttribute("href", new RegExp("http://127\\.0\\.0\\.1:8000/portal/jangan-jangan-negeri-ini-terlalu-pintar-hingga-lupa-menjadi-benar"));
});
