import CloseIcon from "@mui/icons-material/Close"
import ExpandMoreIcon from "@mui/icons-material/ExpandMore"
import RemoveCircleOutlinedIcon from "@mui/icons-material/RemoveCircleOutlined"
import RestoreIcon from "@mui/icons-material/Restore"
import SearchIcon from "@mui/icons-material/Search"
import {
  Alert,
  Box,
  Button,
  Chip,
  Dialog,
  DialogContent,
  DialogTitle,
  IconButton,
  Paper,
  Stack,
  TextField,
  Typography,
} from "@mui/material"
import { useState } from "react"
import { searchCardPrintings } from "../services/scannerService"
import { CardCandidate, ScannedCard } from "../types/scan"
import { CardFinish } from "../types/selection"
import CardCandidateCard from "./CardCandidateCard"
import ZoomableCardImage from "./ZoomableCardImage"

type DetectedCardResultProps = {
  index: number
  isDisregarded: boolean
  finish?: CardFinish
  onFinishChange: (finish: CardFinish) => void
  onMatchesChange: (matches: CardCandidate[]) => void
  onSelect: (candidateId: string) => void
  onToggleDisregarded: () => void
  result: ScannedCard
  selectedId?: string
}

const DetectedCardResult = ({
  index,
  isDisregarded,
  finish,
  onFinishChange,
  onMatchesChange,
  onSelect,
  onToggleDisregarded,
  result,
  selectedId,
}: DetectedCardResultProps) => {
  const [isAlternativesOpen, setIsAlternativesOpen] = useState(false)
  const [searchQuery, setSearchQuery] = useState(result.text)
  const [setFilterQuery, setSetFilterQuery] = useState("")
  const [isSearching, setIsSearching] = useState(false)
  const [searchError, setSearchError] = useState<string | null>(null)
  const suggestedMatch =
    result.matches.find(
      (match) => match.id === result.suggested_printing_id,
    ) ?? result.matches[0]
  const selectedMatch = result.matches.find((match) => match.id === selectedId)
  const alternatives = result.matches.filter((match) => match.id !== selectedId)
  const normalizedSetSearchQuery = setFilterQuery.trim().toLocaleLowerCase()
  const filteredAlternatives = normalizedSetSearchQuery
    ? alternatives.filter(
        (candidate) =>
          candidate.set_name
            .toLocaleLowerCase()
            .includes(normalizedSetSearchQuery) ||
          candidate.set_code
            .toLocaleLowerCase()
            .includes(normalizedSetSearchQuery),
      )
    : alternatives

  const selectMatch = (candidateId: string) => {
    onSelect(candidateId)
    setIsAlternativesOpen(false)
  }

  const searchPrintings = async () => {
    const query = searchQuery.trim()
    if (query.length < 2) {
      setSearchError("Enter at least two characters.")
      return
    }
    setIsSearching(true)
    setSearchError(null)
    try {
      const matches = await searchCardPrintings(query)
      if (matches.length === 0) {
        setSearchError("No matching card printings were found.")
      } else {
        onMatchesChange(matches)
        setIsAlternativesOpen(true)
      }
    } catch {
      setSearchError("The card search could not be completed.")
    } finally {
      setIsSearching(false)
    }
  }

  return (
    <Paper
      component="section"
      variant="outlined"
      sx={{
        bgcolor: isDisregarded ? "action.hover" : "background.paper",
        p: { xs: 2, lg: 2.5 },
      }}
    >
      <Stack
        direction={{ xs: "column", sm: "row" }}
        sx={{
          alignItems: { sm: "flex-start" },
          justifyContent: "space-between",
          gap: 1.5,
          mb: 2.5,
        }}
      >
        <Box>
          <Typography component="h2" variant="h5" sx={{ fontWeight: 750 }}>
            Card {index + 1}
          </Typography>
          <Typography color="text.secondary" sx={{ mt: 0.35 }}>
            Recognized text: {result.text || "No text recognized"}
          </Typography>
          {result.recognition_source === "global_visual" && (
            <Chip
              color="secondary"
              label="Identified from artwork"
              size="small"
              sx={{ mt: 1 }}
            />
          )}
        </Box>
        <Stack
          direction="row"
          sx={{
            flexWrap: "wrap",
            gap: 0.75,
            justifyContent: { sm: "flex-end" },
          }}
        >
          {result.texts.map((text, textIndex) => (
            <Chip
              key={`${text.text}-${textIndex}`}
              label={`${text.text} · ${Math.round(text.confidence * 100)}% OCR`}
              size="small"
              variant="outlined"
            />
          ))}
          <Button
            color={isDisregarded ? "primary" : "warning"}
            onClick={onToggleDisregarded}
            size="small"
            startIcon={
              isDisregarded ? <RestoreIcon /> : <RemoveCircleOutlinedIcon />
            }
            variant="outlined"
          >
            {isDisregarded ? "Include card" : "Disregard card"}
          </Button>
        </Stack>
      </Stack>

      {isDisregarded && (
        <Alert severity="info" sx={{ mb: 2 }}>
          This card is disregarded and is not included in the selected-card
          total.
        </Alert>
      )}

      <Stack
        component="form"
        direction={{ xs: "column", sm: "row" }}
        onSubmit={(event) => {
          event.preventDefault()
          void searchPrintings()
        }}
        sx={{ alignItems: { sm: "flex-start" }, gap: 1, mb: 2 }}
      >
        <TextField
          error={Boolean(searchError)}
          fullWidth
          helperText={
            searchError ??
            "Enter the title you can read to load all of its printings."
          }
          label="Search this card by title"
          onChange={(event) => setSearchQuery(event.target.value)}
          size="small"
          value={searchQuery}
        />
        <Button
          disabled={isSearching || searchQuery.trim().length < 2}
          startIcon={<SearchIcon />}
          type="submit"
          variant="outlined"
          sx={{ minWidth: 120 }}
        >
          {isSearching ? "Searching…" : "Search"}
        </Button>
      </Stack>

      <Box
        sx={{
          display: "grid",
          gap: 2,
          gridTemplateColumns: {
            xs: "1fr",
            sm: result.card_image ? "190px minmax(0, 1fr)" : "1fr",
            lg: result.card_image ? "240px minmax(0, 1fr)" : "1fr",
          },
        }}
      >
        {result.card_image && (
          <ZoomableCardImage
            alt={`segmented card ${index + 1}`}
            image={result.card_image}
            variant="segmented"
          />
        )}

        <Box sx={{ minWidth: 0 }}>
          {result.recognition_status !== "confident" &&
            result.matches.length > 0 && (
              <Alert
                severity={
                  result.recognition_status === "visual_index_unavailable"
                    ? "info"
                    : "warning"
                }
                sx={{ mb: 1.5 }}
              >
                {result.recognition_status === "ambiguous"
                  ? "Several printings look alike. Confirm the correct printing."
                  : result.recognition_status === "low_confidence"
                    ? "The artwork match is uncertain. Confirm the correct printing."
                    : "Visual matching is unavailable. Results are ranked by the recognized title."}
              </Alert>
            )}
          {selectedMatch ? (
            <Box>
              <CardCandidateCard
                candidate={selectedMatch}
                finish={finish}
                isSelected
                isSuggested={selectedMatch.id === suggestedMatch?.id}
                onFinishChange={onFinishChange}
              />
              {alternatives.length > 0 && (
                <Button
                  onClick={() => setIsAlternativesOpen(true)}
                  size="small"
                  startIcon={<ExpandMoreIcon />}
                  sx={{ my: 1.5 }}
                >
                  Choose from {alternatives.length} alternative
                  {alternatives.length === 1 ? "" : "s"}
                </Button>
              )}
            </Box>
          ) : (
            <Box>
              {result.matches.length === 0 ? (
                <Alert severity="warning">
                  No matching card printings were found.
                </Alert>
              ) : (
                <Button
                  onClick={() => setIsAlternativesOpen(true)}
                  startIcon={<ExpandMoreIcon />}
                  variant="outlined"
                >
                  Choose from {result.matches.length} possible printings
                </Button>
              )}
            </Box>
          )}
        </Box>
      </Box>
      <Dialog
        fullWidth
        maxWidth="xl"
        onClose={() => setIsAlternativesOpen(false)}
        open={isAlternativesOpen}
      >
        <DialogTitle sx={{ pr: 7 }}>
          Choose the correct printing for Card {index + 1}
          <Typography color="text.secondary" variant="body2">
            Compare each printing with the segmented card from your upload.
          </Typography>
        </DialogTitle>
        <IconButton
          aria-label="Close alternatives"
          onClick={() => setIsAlternativesOpen(false)}
          sx={{ position: "absolute", right: 12, top: 12 }}
        >
          <CloseIcon />
        </IconButton>
        <DialogContent dividers>
          <TextField
            fullWidth
            label="Filter by set"
            onChange={(event) => setSetFilterQuery(event.target.value)}
            placeholder="Search by set name or code"
            size="small"
            slotProps={{
              input: {
                startAdornment: <SearchIcon color="action" sx={{ mr: 1 }} />,
              },
            }}
            sx={{ mb: 3 }}
            value={setFilterQuery}
          />
          <Box
            sx={{
              alignItems: "start",
              display: "grid",
              gap: 3,
              gridTemplateColumns: {
                xs: "1fr",
                md: result.card_image ? "260px minmax(0, 1fr)" : "1fr",
              },
            }}
          >
            {result.card_image && (
              <Box sx={{ position: { md: "sticky" }, top: { md: 0 } }}>
                <Typography variant="subtitle2" sx={{ mb: 1 }}>
                  Your segmented card
                </Typography>
                <ZoomableCardImage
                  alt={`segmented card ${index + 1}`}
                  image={result.card_image}
                  variant="segmented"
                />
              </Box>
            )}
            {filteredAlternatives.length > 0 ? (
              <Box
                aria-label="Alternative card printings"
                sx={{
                  display: "grid",
                  gap: 2,
                  gridTemplateColumns: {
                    xs: "minmax(0, 1fr)",
                    sm: "repeat(2, minmax(0, 1fr))",
                    lg: "repeat(3, minmax(0, 1fr))",
                  },
                }}
              >
                {filteredAlternatives.map((candidate) => (
                  <CardCandidateCard
                    candidate={candidate}
                    comparisonMode
                    isSuggested={candidate.id === suggestedMatch?.id}
                    key={candidate.id}
                    onSelect={() => selectMatch(candidate.id)}
                  />
                ))}
              </Box>
            ) : (
              <Alert severity="info">
                No alternative printings match that set.
              </Alert>
            )}
          </Box>
        </DialogContent>
      </Dialog>
    </Paper>
  )
}

export default DetectedCardResult
