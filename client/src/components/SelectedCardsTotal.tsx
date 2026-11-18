import ContentCopyIcon from "@mui/icons-material/ContentCopy"
import { Box, Button, Chip, Paper, Stack, Typography } from "@mui/material"
import { useState } from "react"
import { SelectedCard } from "../types/selection"

type SelectedCardsTotalProps = {
  cards: SelectedCard[]
}

const priceKey = (currency: "usd" | "eur", finish: SelectedCard["finish"]) =>
  finish === "foil" ? `${currency}_foil` : currency

const sumPrices = (cards: SelectedCard[], currency: "usd" | "eur") =>
  cards.reduce((total, { card, finish }) => {
    const price = card.prices[priceKey(currency, finish)]
    return price ? total + Number(price) : total
  }, 0)

const countPrices = (cards: SelectedCard[], currency: "usd" | "eur") =>
  cards.filter(({ card, finish }) => card.prices[priceKey(currency, finish)]).length

const cardPrice = (
  selectedCard: SelectedCard,
  currency: "usd" | "eur",
) => selectedCard.card.prices[priceKey(currency, selectedCard.finish)]

const SelectedCardsTotal = ({ cards }: SelectedCardsTotalProps) => {
  const [copyStatus, setCopyStatus] = useState<"idle" | "copied" | "error">(
    "idle",
  )
  const usdCount = countPrices(cards, "usd")
  const eurCount = countPrices(cards, "eur")
  const usdTotal = sumPrices(cards, "usd")
  const eurTotal = sumPrices(cards, "eur")
  const foilCount = cards.filter(({ finish }) => finish === "foil").length

  const copyCards = async () => {
    const cardLines = cards.map((selectedCard, index) => {
      const { card, finish } = selectedCard
      const usdPrice = cardPrice(selectedCard, "usd")
      const eurPrice = cardPrice(selectedCard, "eur")
      const prices = [
        usdPrice ? `$${Number(usdPrice).toFixed(2)} USD` : null,
        eurPrice ? `€${Number(eurPrice).toFixed(2)} EUR` : null,
      ].filter(Boolean)

      return `${index + 1}. ${card.name} — ${card.set_name} (${card.set_code.toUpperCase()}) #${card.collector_number}${finish === "foil" ? " — Foil" : ""} — ${prices.join(" / ") || "No price available"}`
    })
    const totals = [
      usdCount > 0 ? `$${usdTotal.toFixed(2)} USD` : null,
      eurCount > 0 ? `€${eurTotal.toFixed(2)} EUR` : null,
    ].filter(Boolean)
    const text = [
      `Selected cards (${cards.length})`,
      ...cardLines,
      `Total: ${totals.join(" / ") || "No prices available"}`,
    ].join("\n")

    try {
      await navigator.clipboard.writeText(text)
      setCopyStatus("copied")
    } catch {
      setCopyStatus("error")
    }
    window.setTimeout(() => setCopyStatus("idle"), 2000)
  }

  return (
    <Paper
      component="section"
      variant="outlined"
      sx={{
        bgcolor: "primary.main",
        borderColor: "primary.main",
        color: "primary.contrastText",
        p: { xs: 2, md: 2.5 },
      }}
    >
      <Stack
        direction={{ xs: "column", sm: "row" }}
        sx={{ alignItems: { sm: "center" }, gap: 2, justifyContent: "space-between" }}
      >
        <Box>
          <Typography component="h2" variant="h6" sx={{ fontWeight: 750 }}>
            Selected cards value
          </Typography>
          <Typography sx={{ opacity: 0.78 }} variant="body2">
            Prices for {cards.length} selected card{cards.length === 1 ? "" : "s"}
            {foilCount > 0 ? ` · ${foilCount} foil` : ""}
          </Typography>
        </Box>
        <Stack direction="row" sx={{ flexWrap: "wrap", gap: 1 }}>
          {usdCount > 0 && (
            <Chip
              label={`$${usdTotal.toFixed(2)} USD${usdCount < cards.length ? ` · ${usdCount} priced` : ""}`}
              sx={{ bgcolor: "#fff", fontSize: "1rem", fontWeight: 750 }}
            />
          )}
          {eurCount > 0 && (
            <Chip
              label={`€${eurTotal.toFixed(2)} EUR${eurCount < cards.length ? ` · ${eurCount} priced` : ""}`}
              sx={{ bgcolor: "#fff", fontSize: "1rem", fontWeight: 750 }}
            />
          )}
          {usdCount === 0 && eurCount === 0 && (
            <Typography sx={{ opacity: 0.8 }}>No prices available</Typography>
          )}
          {cards.length > 0 && (
            <Button
              color="inherit"
              onClick={() => void copyCards()}
              size="small"
              startIcon={<ContentCopyIcon />}
              sx={{
                borderColor: "rgba(255, 255, 255, 0.65)",
                whiteSpace: "nowrap",
              }}
              variant="outlined"
            >
              {copyStatus === "copied"
                ? "Copied"
                : copyStatus === "error"
                  ? "Copy failed"
                  : "Copy list"}
            </Button>
          )}
        </Stack>
      </Stack>
      {cards.length > 0 && (
        <Stack
          component="ul"
          spacing={0.75}
          sx={{ listStyle: "none", m: 0, mt: 2, p: 0 }}
        >
          {cards.map((selectedCard, index) => {
            const usdPrice = cardPrice(selectedCard, "usd")
            const eurPrice = cardPrice(selectedCard, "eur")

            return (
              <Stack
                component="li"
                direction="row"
                key={`${selectedCard.card.id}-${index}`}
                sx={{
                  alignItems: "center",
                  bgcolor: "rgba(255, 255, 255, 0.1)",
                  borderRadius: 1,
                  gap: 1.5,
                  justifyContent: "space-between",
                  px: 1.25,
                  py: 0.75,
                }}
              >
                <Box sx={{ minWidth: 0 }}>
                  <Typography noWrap variant="body2" sx={{ fontWeight: 700 }}>
                    {selectedCard.card.name}
                  </Typography>
                  <Typography
                    noWrap
                    variant="caption"
                    sx={{ opacity: 0.78 }}
                  >
                    {selectedCard.card.set_name} ({selectedCard.card.set_code.toUpperCase()}) · #
                    {selectedCard.card.collector_number}
                    {selectedCard.finish === "foil" ? " · Foil" : ""}
                  </Typography>
                </Box>
                <Typography
                  noWrap
                  variant="body2"
                  sx={{ fontWeight: 700, textAlign: "right" }}
                >
                  {usdPrice ? `$${Number(usdPrice).toFixed(2)}` : ""}
                  {usdPrice && eurPrice ? " · " : ""}
                  {eurPrice ? `€${Number(eurPrice).toFixed(2)}` : ""}
                  {!usdPrice && !eurPrice ? "No price" : ""}
                </Typography>
              </Stack>
            )
          })}
        </Stack>
      )}
    </Paper>
  )
}

export default SelectedCardsTotal
