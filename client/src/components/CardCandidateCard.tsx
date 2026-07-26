import CheckCircleIcon from "@mui/icons-material/CheckCircle"
import LaunchIcon from "@mui/icons-material/Launch"
import {
  Box,
  Button,
  Chip,
  Link,
  Paper,
  Stack,
  ToggleButton,
  ToggleButtonGroup,
  Typography,
} from "@mui/material"
import { CardCandidate } from "../types/scan"
import { CardFinish } from "../types/selection"
import ZoomableCardImage from "./ZoomableCardImage"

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

type CardCandidateCardProps = {
  candidate: CardCandidate
  comparisonMode?: boolean
  isSelected?: boolean
  isSuggested?: boolean
  finish?: CardFinish
  onFinishChange?: (finish: CardFinish) => void
  onSelect?: () => void
}

const CardCandidateCard = ({
  candidate,
  comparisonMode = false,
  isSelected = false,
  isSuggested = false,
  finish = "nonfoil",
  onFinishChange,
  onSelect,
}: CardCandidateCardProps) => {
  const image =
    candidate.image_uris?.normal ??
    candidate.image_uris?.large ??
    candidate.image_uris?.small
  const detailImage =
    candidate.image_uris?.png ?? candidate.image_uris?.large ?? image
  const prices = Object.entries(candidate.prices).filter(([, value]) => value)
  const purchaseLinks = Object.entries(candidate.purchase_uris ?? {}).filter(
    (entry): entry is [string, string] => Boolean(entry[1]),
  )
  const hasFoilPrice = Boolean(
    candidate.prices.usd_foil || candidate.prices.eur_foil,
  )
  const displayedScore = candidate.visual_score ?? candidate.score
  const scoreLabel =
    candidate.visual_score === null ? "name match" : "visual match"

  return (
    <Paper
      variant="outlined"
      sx={{
        borderColor: isSelected ? "primary.main" : "divider",
        boxShadow: isSelected ? "0 8px 24px rgba(31, 77, 71, 0.08)" : "none",
        height: "100%",
        overflow: "hidden",
        p: 1.5,
      }}
    >
      <Stack
        direction={comparisonMode ? "column" : { xs: "column", sm: "row" }}
        spacing={1.75}
      >
        {image && (
          <ZoomableCardImage
            alt={`${candidate.name} card printing`}
            detailImage={detailImage ?? undefined}
            image={image}
            variant={comparisonMode ? "comparison" : "candidate"}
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
          <Stack direction="row" sx={{ flexWrap: "wrap", gap: 0.75 }}>
            {isSelected && (
              <Chip
                color="primary"
                icon={<CheckCircleIcon />}
                label="Selected"
                size="small"
              />
            )}
            {isSuggested && !isSelected && (
              <Chip label="Scanner suggestion" size="small" variant="outlined" />
            )}
            <Chip
              color={isSelected ? "default" : "primary"}
              label={`${Math.round(displayedScore * 100)}% ${scoreLabel}`}
              size="small"
            />
            {candidate.visual_score !== null && (
              <Chip
                label={`${Math.round((candidate.name_score ?? candidate.score) * 100)}% name match`}
                size="small"
                variant="outlined"
              />
            )}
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
          {isSelected && hasFoilPrice && onFinishChange && (
            <Box>
              <Typography
                color="text.secondary"
                variant="caption"
                sx={{ display: "block", fontWeight: 700, mb: 0.5 }}
              >
                FINISH
              </Typography>
              <ToggleButtonGroup
                exclusive
                onChange={(_, value: CardFinish | null) => {
                  if (value) onFinishChange(value)
                }}
                size="small"
                value={finish}
              >
                <ToggleButton value="nonfoil">Non-foil</ToggleButton>
                <ToggleButton value="foil">Foil</ToggleButton>
              </ToggleButtonGroup>
            </Box>
          )}
          {onSelect && (
            <Button
              disabled={isSelected}
              onClick={onSelect}
              size="small"
              startIcon={isSelected ? <CheckCircleIcon /> : undefined}
              sx={{ alignSelf: "flex-start", mt: "auto" }}
              variant={isSelected ? "text" : "outlined"}
            >
              {isSelected ? "Selected printing" : "Select this printing"}
            </Button>
          )}
        </Stack>
      </Stack>
    </Paper>
  )
}

export default CardCandidateCard
