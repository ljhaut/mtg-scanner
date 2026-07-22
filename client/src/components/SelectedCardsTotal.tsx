import { Box, Chip, Paper, Stack, Typography } from "@mui/material"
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

const SelectedCardsTotal = ({ cards }: SelectedCardsTotalProps) => {
  const usdCount = countPrices(cards, "usd")
  const eurCount = countPrices(cards, "eur")
  const usdTotal = sumPrices(cards, "usd")
  const eurTotal = sumPrices(cards, "eur")
  const foilCount = cards.filter(({ finish }) => finish === "foil").length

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
        </Stack>
      </Stack>
    </Paper>
  )
}

export default SelectedCardsTotal
