import RestartAltIcon from "@mui/icons-material/RestartAlt"
import {
  Alert,
  Box,
  Button,
  Chip,
  Divider,
  Paper,
  Stack,
  Typography,
} from "@mui/material"
import { ScanResponse } from "../types/scan"
import CardCandidateCard from "./CardCandidateCard"

interface ScanResultsProps {
  imageUrl: string
  scan: ScanResponse
  onReset: () => void
}

const ScanResults = ({ imageUrl, scan, onReset }: ScanResultsProps) => (
  <Stack spacing={3}>
    <Paper variant="outlined" sx={{ p: { xs: 2, md: 3 } }}>
      <Stack direction={{ xs: "column", md: "row" }} spacing={3}>
        <Box sx={{ flex: "0 0 38%" }}>
          <Typography component="h2" variant="h6" sx={{ mb: 1.5 }}>
            Uploaded image
          </Typography>
          <Box
            alt="Original uploaded card image"
            component="img"
            src={imageUrl}
            sx={{
              borderRadius: 1.5,
              display: "block",
              maxHeight: 620,
              objectFit: "contain",
              width: "100%",
            }}
          />
        </Box>
        <Divider
          flexItem
          orientation="vertical"
          sx={{ display: { xs: "none", md: "block" } }}
        />
        <Stack spacing={3} sx={{ flex: 1, minWidth: 0 }}>
          {scan.results.length === 0 ? (
            <Alert severity="info">No cards were detected in this image.</Alert>
          ) : (
            scan.results.map((result, index) => (
              <Box key={result.mask_index}>
                <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
                  {result.card_image && (
                    <Box
                      alt={`Segmented card ${index + 1}`}
                      component="img"
                      src={result.card_image}
                      sx={{
                        alignSelf: { xs: "center", sm: "flex-start" },
                        maxHeight: 260,
                        objectFit: "contain",
                        width: { xs: "65%", sm: 150 },
                      }}
                    />
                  )}
                  <Box sx={{ minWidth: 0 }}>
                    <Typography
                      component="h2"
                      variant="h5"
                      sx={{ fontWeight: 750 }}
                    >
                      Card {index + 1}
                    </Typography>
                    <Typography color="text.secondary" sx={{ mt: 0.5 }}>
                      Recognized text: {result.text || "No text recognized"}
                    </Typography>
                    {result.texts.length > 0 && (
                      <Stack
                        direction="row"
                        sx={{ flexWrap: "wrap", gap: 1, mt: 1.5 }}
                      >
                        {result.texts.map((text, textIndex) => (
                          <Chip
                            key={`${text.text}-${textIndex}`}
                            label={`${text.text} · ${Math.round(text.confidence * 100)}% OCR`}
                            size="small"
                            variant="outlined"
                          />
                        ))}
                      </Stack>
                    )}
                  </Box>
                </Stack>
                <Stack spacing={1.5} sx={{ mt: 2 }}>
                  {result.matches.length > 0 ? (
                    result.matches.map((candidate) => (
                      <CardCandidateCard
                        candidate={candidate}
                        key={candidate.id}
                      />
                    ))
                  ) : (
                    <Alert severity="warning">
                      No matching card printings were found.
                    </Alert>
                  )}
                </Stack>
              </Box>
            ))
          )}
        </Stack>
      </Stack>
    </Paper>
    <Button
      onClick={onReset}
      startIcon={<RestartAltIcon />}
      variant="contained"
      sx={{ alignSelf: "flex-start" }}
    >
      Scan another image
    </Button>
  </Stack>
)

export default ScanResults
