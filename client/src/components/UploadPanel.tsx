import AddPhotoAlternateIcon from "@mui/icons-material/AddPhotoAlternate"
import CheckCircleIcon from "@mui/icons-material/CheckCircle"
import CloudUploadIcon from "@mui/icons-material/CloudUpload"
import {
  Alert,
  Box,
  Button,
  CircularProgress,
  LinearProgress,
  Stack,
  Typography,
} from "@mui/material"

interface UploadPanelProps {
  error: string | null
  isUploading: boolean
  selectedImage: File | null
  onImageChange: (image: File | null) => void
  onUpload: () => void
}

const UploadPanel = ({
  error,
  isUploading,
  selectedImage,
  onImageChange,
  onUpload,
}: UploadPanelProps) => (
  <Box
    component="section"
    aria-labelledby="upload-title"
    sx={{
      bgcolor: "#fff",
      border: "1px dashed",
      borderColor: selectedImage ? "primary.main" : "divider",
      borderRadius: 2,
      p: { xs: 3, md: 5 },
      textAlign: "center",
    }}
  >
    <Stack spacing={2.5} sx={{ alignItems: "center" }}>
      <Box
        sx={{
          alignItems: "center",
          bgcolor: "primary.main",
          borderRadius: "50%",
          color: "#fff",
          display: "flex",
          height: 64,
          justifyContent: "center",
          width: 64,
        }}
      >
        {selectedImage ? (
          <CheckCircleIcon fontSize="large" />
        ) : (
          <AddPhotoAlternateIcon fontSize="large" />
        )}
      </Box>

      <Box>
        <Typography id="upload-title" component="h2" variant="h5">
          {selectedImage ? selectedImage.name : "Select card artwork"}
        </Typography>
        <Typography color="text.secondary" sx={{ mt: 0.75 }}>
          JPEG, PNG, and WebP up to 10 MB. You can also paste an image from your
          clipboard.
        </Typography>
      </Box>

      <Button
        component="label"
        disabled={isUploading}
        startIcon={<CloudUploadIcon />}
        variant="contained"
      >
        Choose image
        <input
          accept="image/jpeg,image/png,image/webp"
          disabled={isUploading}
          hidden
          type="file"
          onChange={(event) => onImageChange(event.target.files?.[0] ?? null)}
        />
      </Button>
      <Button
        disabled={!selectedImage || isUploading}
        onClick={onUpload}
        startIcon={isUploading ? <CircularProgress size={16} /> : undefined}
        variant="outlined"
      >
        {isUploading ? "Scanning…" : "Upload and scan"}
      </Button>
      {isUploading && <LinearProgress sx={{ width: "100%" }} />}
      {error && (
        <Alert severity="error" sx={{ width: "100%" }}>
          {error}
        </Alert>
      )}
    </Stack>
  </Box>
)

export default UploadPanel
