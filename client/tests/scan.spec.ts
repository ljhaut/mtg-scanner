import { expect, test, type Page } from "@playwright/test"

const candidate = (name: string, visualScore?: number | null) => ({
  id: name,
  name,
  set_code: "tst",
  set_name: "Test Set",
  collector_number: "1",
  rarity: "common",
  prices: { usd: "1.00", usd_foil: "3.00" },
  score: 0.8,
  visual_score: visualScore,
})

const result = (mask_index: number, match: ReturnType<typeof candidate>) => ({
  mask_index,
  text: match.name,
  texts: [],
  matches: [match],
  recognition_status: "visual_index_unavailable",
  recognition_source: "none",
  suggested_printing_id: match.id,
})

const fileInput = (page: Page) => page.locator('input[type="file"]')
const upload = (page: Page) => page.getByRole("button", { name: "Upload and scan" })
const choose = (page: Page, name: string) =>
  fileInput(page).setInputFiles({ name, mimeType: "image/png", buffer: Buffer.from("mock") })

const card = (page: Page, n: number) => page.locator("section").filter({
  has: page.getByRole("heading", { name: `Card ${n}`, exact: true }),
})

const paste = (page: Page) => page.evaluate(() => {
  const clipboardData = new DataTransfer()
  clipboardData.items.add(new File(["mock"], "pasted.png", { type: "image/png" }))
  window.dispatchEvent(new ClipboardEvent("paste", { clipboardData }))
})

test("keeps the scanned image paired with results and retains failed drafts", async ({ page }) => {
  let calls = 0
  let release!: () => void
  const pending = new Promise<void>((resolve) => { release = resolve })
  await page.route("**/api/image-upload", async (route) => {
    calls += 1
    if (calls === 1) await pending
    if (calls === 2) {
      await route.fulfill({ status: 400, json: { detail: "Try again" } })
      return
    }
    await route.fulfill({ json: { results: [] } })
  })
  await page.goto("/")
  await choose(page, "first.png")
  await upload(page).click()
  try {
    await expect(fileInput(page)).toBeDisabled()
    await paste(page)
    await expect(page.getByText("first.png", { exact: true })).toBeVisible()
  } finally {
    release()
  }
  await expect(page.getByText("0 cards detected in first.png.")).toBeVisible()
  const preview = page.getByAltText("Original uploaded card image")
  await expect(preview).toHaveAttribute("src", /^blob:/)
  const url = await preview.getAttribute("src")
  await paste(page)
  await expect(preview).toHaveAttribute("src", url ?? "")
  await expect(page.getByText("0 cards detected in first.png.")).toBeVisible()
  await page.getByRole("button", { name: "Scan another image" }).click()
  await expect(fileInput(page)).toBeEnabled()
  await choose(page, "retry.png")
  await upload(page).click()
  await expect(page.getByText("Try again")).toBeVisible()
  await expect(page.getByText("retry.png", { exact: true })).toBeVisible()
  await upload(page).click()
  await expect(page.getByText("0 cards detected in retry.png.")).toBeVisible()
})

test("exclusion preserves finish and keeps corrected cards out of totals and export", async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText: async (text: string) => { document.documentElement.dataset.copied = text } },
    })
  })
  await page.route("**/api/image-upload", (route) => route.fulfill({ json: {
    results: [result(0, candidate("Original")), result(1, candidate("Other"))],
  } }))
  await page.route("**/api/cards/printings/search?*", (route) => route.fulfill({
    json: { results: [candidate("Corrected")] },
  }))
  await page.goto("/")
  await choose(page, "cards.png")
  await upload(page).click()
  const row = card(page, 1)
  const totals = page.locator("section").filter({ has: page.getByRole("heading", { name: "Selected cards value" }) })
  await row.getByRole("button", { name: "Foil", exact: true }).click()
  await row.getByRole("button", { name: "Disregard card" }).click()
  await expect(totals).not.toContainText("Original")
  await row.getByRole("button", { name: "Include card" }).click()
  await expect(row.getByRole("button", { name: "Foil", exact: true })).toHaveAttribute("aria-pressed", "true")
  await row.getByRole("button", { name: "Disregard card" }).click()
  await row.getByLabel("Search this card by title").fill("Corrected")
  await row.getByRole("button", { name: "Search", exact: true }).click()
  await page.getByRole("button", { name: "Close alternatives" }).click()
  await expect(row.getByRole("heading", { name: "Corrected" })).toBeVisible()
  await expect(totals).not.toContainText("Corrected")
  await totals.getByRole("button", { name: "Copy list" }).click()
  await expect(page.locator("html")).toHaveAttribute("data-copied", /Other/)
  const copied = await page.locator("html").getAttribute("data-copied")
  expect(copied).not.toMatch(/Original|Corrected/)
  await row.getByRole("button", { name: "Include card" }).click()
  await expect(totals).toContainText("Corrected")
})

test("distinguishes absent visual scores from actual zero and positive scores", async ({ page }) => {
  const matches = [candidate("Omitted"), candidate("Null", null), candidate("Zero", 0), candidate("Positive", 0.75)]
  await page.route("**/api/image-upload", (route) => route.fulfill({ json: {
    results: matches.map((match, index) => result(index, match)),
  } }))
  await page.goto("/")
  await choose(page, "scores.png")
  await upload(page).click()
  for (const index of [1, 2]) {
    await expect(card(page, index).getByText("80% name match", { exact: true })).toHaveCount(1)
    await expect(card(page, index).getByText(/% visual match/)).toHaveCount(0)
  }
  await expect(card(page, 3).getByText("0% visual match", { exact: true })).toBeVisible()
  await expect(card(page, 4).getByText("75% visual match", { exact: true })).toBeVisible()
})
