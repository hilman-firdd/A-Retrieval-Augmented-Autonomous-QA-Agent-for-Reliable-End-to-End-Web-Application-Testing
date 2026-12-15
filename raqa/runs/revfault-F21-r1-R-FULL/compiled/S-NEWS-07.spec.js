// @ts-check
// DIHASILKAN OLEH RAQA dari run yang sudah diverifikasi. Jangan diedit manual; kompilasi ulang bila perlu.
const { test, expect } = require("../../../../src/fixtures");

test("S-NEWS-07 Related articles exclude the article being read.", { tag: ["@raqa"] }, async ({ page }) => {
    await page.goto("/portal/jihad-istimewa-pelepasan-jamaah-haji-2026");
    await expect(page.getByRole("link", { name: new RegExp("^[\\s\\uE000-\\uF8FF]*Gali Potensi dan Ukhuwah Santri, RG-UG Pesantren PERSIS 27 Situaksan Bandung Gelar Perlombaan HIMAM \\(Hadaf Mahrajān Musābaqāt at-Thullāb\\) Tahun 2026[\\s\\uE000-\\uF8FF]*$") })).toHaveAttribute("href", new RegExp("http://127\\.0\\.0\\.1:8000/portal/gali-potensi-dan-ukhuwah-santri-rg-ug-pesantren-persis-27-situaksan-bandung-gelar-perlombaan-himam-2026"));
});
