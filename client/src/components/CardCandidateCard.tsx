import LaunchIcon from "@mui/icons-material/Launch"
import { Box, Chip, Link, Paper, Stack, Typography } from "@mui/material"
import { CardCandidate } from "../types/scan"

const priceLabels: Record<string, string> = {
  usd: "USD",
  usd_foil: "USD foil",
  usd_etched: "USD etched",
  eur: "EUR",
  eur_foil: "EUR foil",
  tix: "Tix",
}

const purchaseLabels: Record<string, string> = {
  tcgplayer: "TCGplayer",
  cardmarket: "Cardmarket",
  cardhoarder: "Cardhoarder",
}

interface CardCandidateCardProps {
  candidate: CardCandidate
}

const CardCandidateCard = ({ candidate }: CardCandidateCardProps) => {
  const image =
    candidate.image_uris?.normal ??
    candidate.image_uris?.large ??
    candidate.image_uris?.small
  const prices = Object.entries(candidate.prices).filter(([, value]) => value)
  const purchaseLinks = Object.entries(candidate.purchase_uris ?? {}).filter(
    (entry): entry is [string, string] => Boolean(entry[1]),
  )

  return (
    <Paper variant="outlined" sx={{ overflow: "hidden", p: 2 }}>
      <Stack direction={{ xs: "column", sm: "row" }} spacing={2.5}>
        {image && (
          <Box
            alt={`${candidate.name} card printing`}
            component="img"
            src={image}
            sx={{
              alignSelf: { xs: "center", sm: "flex-start" },
              borderRadius: 1.5,
              maxWidth: 190,
              width: { xs: "70%", sm: 140 },
            }}
          />
        )}
        <Stack spacing={1.4} sx={{ flex: 1, minWidth: 0 }}>
          <Box>
            <Typography component="h4" variant="h6" sx={{ fontWeight: 750 }}>
              {candidate.name}
            </Typography>
            <Typography color="text.secondary" variant="body2">
              {candidate.set_name} ({candidate.set_code.toUpperCase()}) · #
              {candidate.collector_number}
            </Typography>
          </Box>
          <Stack direction="row" sx={{ flexWrap: "wrap", gap: 1 }}>
            <Chip
              color="primary"
              label={`${Math.round(candidate.score * 100)}% match`}
              size="small"
            />
            <Chip label={candidate.rarity} size="small" variant="outlined" />
            {candidate.released_at && (
              <Chip
                label={new Intl.DateTimeFormat(undefined, {
                  dateStyle: "medium",
                }).format(new Date(`${candidate.released_at}T00:00:00`))}
                size="small"
                variant="outlined"
              />
            )}
          </Stack>
          {prices.length > 0 && (
            <Box>
              <Typography
                color="text.secondary"
                variant="caption"
                sx={{ fontWeight: 700 }}
              >
                PRICES
              </Typography>
              <Stack direction="row" sx={{ flexWrap: "wrap", gap: 1, mt: 0.5 }}>
                {prices.map(([key, value]) => (
                  <Chip
                    key={key}
                    label={`${priceLabels[key] ?? key}: ${value}`}
                    size="small"
                  />
                ))}
              </Stack>
            </Box>
          )}
          {purchaseLinks.length > 0 && (
            <Stack direction="row" sx={{ flexWrap: "wrap", gap: 2 }}>
              {purchaseLinks.map(([key, url]) => (
                <Link
                  key={key}
                  href={url}
                  rel="noreferrer"
                  target="_blank"
                  underline="hover"
                >
                  {purchaseLabels[key] ?? key}{" "}
                  <LaunchIcon sx={{ fontSize: 13 }} />
                </Link>
              ))}
            </Stack>
          )}
        </Stack>
      </Stack>
    </Paper>
  )
}

export default CardCandidateCard
