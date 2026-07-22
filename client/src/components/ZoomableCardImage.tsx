import CloseIcon from "@mui/icons-material/Close"
import RestartAltIcon from "@mui/icons-material/RestartAlt"
import ZoomInIcon from "@mui/icons-material/ZoomIn"
import ZoomOutIcon from "@mui/icons-material/ZoomOut"
import {
  Box,
  ButtonBase,
  Dialog,
  DialogContent,
  IconButton,
  Paper,
  Stack,
  Tooltip,
  Typography,
} from "@mui/material"
import { useEffect, useRef, useState } from "react"

const MIN_ZOOM = 1
const MAX_ZOOM = 4
const ZOOM_STEP = 0.25

type ZoomableCardImageProps = {
  alt: string
  detailImage?: string
  image: string
  variant?: "candidate" | "comparison" | "segmented"
}

const ZoomableCardImage = ({
  alt,
  detailImage,
  image,
  variant = "candidate",
}: ZoomableCardImageProps) => {
  const initialZoom = variant === "segmented" ? 1.25 : MIN_ZOOM
  const [isOpen, setIsOpen] = useState(false)
  const [zoom, setZoom] = useState(initialZoom)
  const viewportRef = useRef<HTMLDivElement>(null)
  const isLargePreview = variant !== "candidate"

  const changeZoom = (amount: number) => {
    setZoom((value) => Math.min(MAX_ZOOM, Math.max(MIN_ZOOM, value + amount)))
  }

  useEffect(() => {
    if (!isOpen) return

    const frame = requestAnimationFrame(() => {
      const viewport = viewportRef.current
      if (!viewport) return

      viewport.scrollTo({
        behavior: "smooth",
        left: (viewport.scrollWidth - viewport.clientWidth) / 2,
        top: (viewport.scrollHeight - viewport.clientHeight) / 2,
      })
    })

    return () => cancelAnimationFrame(frame)
  }, [isOpen, zoom])

  useEffect(() => {
    if (!isOpen) return

    const handleWheel = (event: WheelEvent) => {
      const viewport = viewportRef.current
      if (!viewport) return
      if (!event.ctrlKey || !(event.target instanceof Node)) return
      if (!viewport.contains(event.target)) return

      event.preventDefault()
      event.stopImmediatePropagation()
      changeZoom(event.deltaY < 0 ? ZOOM_STEP : -ZOOM_STEP)
    }

    document.addEventListener("wheel", handleWheel, {
      capture: true,
      passive: false,
    })
    return () => document.removeEventListener("wheel", handleWheel, true)
  }, [isOpen])

  const close = () => {
    setIsOpen(false)
    setZoom(initialZoom)
  }

  return (
    <>
      <ButtonBase
        aria-label={`Enlarge ${alt}`}
        onClick={() => setIsOpen(true)}
        sx={{
          alignSelf: isLargePreview
            ? "center"
            : { xs: "center", sm: "flex-start" },
          borderRadius: 1.5,
          overflow: "hidden",
          position: "relative",
          width:
            variant === "candidate"
              ? { xs: "68%", sm: 140 }
              : variant === "comparison"
                ? "100%"
                : { xs: "70%", sm: "100%" },
          "&:hover .zoom-indicator, &:focus-visible .zoom-indicator": {
            opacity: 1,
          },
        }}
      >
        <Box
          alt={alt}
          component="img"
          src={image}
          sx={{
            display: "block",
            maxHeight:
              variant === "comparison" ? 440 : variant === "segmented" ? 420 : "none",
            maxWidth:
              variant === "comparison" ? 315 : variant === "segmented" ? 280 : 200,
            objectFit: "contain",
            width: "100%",
          }}
        />
        <Box
          className="zoom-indicator"
          sx={{
            alignItems: "center",
            bgcolor: "rgba(18, 20, 23, 0.78)",
            borderRadius: "50%",
            color: "#fff",
            display: "flex",
            height: 38,
            justifyContent: "center",
            opacity: { xs: 1, md: 0 },
            position: "absolute",
            right: 10,
            top: 10,
            transition: "opacity 160ms ease",
            width: 38,
          }}
        >
          <ZoomInIcon fontSize="small" />
        </Box>
      </ButtonBase>

      <Dialog fullWidth maxWidth="lg" onClose={close} open={isOpen}>
        <DialogContent
          sx={{
            bgcolor: "#171918",
            height: "88vh",
            overflow: "hidden",
            p: 0,
          }}
        >
          <IconButton
            aria-label="Close enlarged card"
            onClick={close}
            sx={{
              bgcolor: "rgba(0, 0, 0, 0.55)",
              color: "#fff",
              position: "absolute",
              right: 12,
              top: 12,
              zIndex: 1,
            }}
          >
            <CloseIcon />
          </IconButton>
          <Paper
            elevation={8}
            sx={{
              left: "50%",
              position: "absolute",
              top: 12,
              transform: "translateX(-50%)",
              zIndex: 1,
            }}
          >
            <Stack direction="row" sx={{ alignItems: "center", p: 0.5 }}>
              <Tooltip title="Zoom out">
                <span>
                  <IconButton
                    aria-label="Zoom out"
                    disabled={zoom <= MIN_ZOOM}
                    onClick={() => changeZoom(-ZOOM_STEP * 2)}
                    size="small"
                  >
                    <ZoomOutIcon />
                  </IconButton>
                </span>
              </Tooltip>
              <Typography
                aria-live="polite"
                sx={{ minWidth: 56, textAlign: "center" }}
                variant="body2"
              >
                {Math.round(zoom * 100)}%
              </Typography>
              <Tooltip title="Zoom in">
                <span>
                  <IconButton
                    aria-label="Zoom in"
                    disabled={zoom >= MAX_ZOOM}
                    onClick={() => changeZoom(ZOOM_STEP * 2)}
                    size="small"
                  >
                    <ZoomInIcon />
                  </IconButton>
                </span>
              </Tooltip>
              <Tooltip title="Reset zoom">
                <span>
                  <IconButton
                    aria-label="Reset zoom"
                    disabled={zoom === initialZoom}
                    onClick={() => setZoom(initialZoom)}
                    size="small"
                  >
                    <RestartAltIcon />
                  </IconButton>
                </span>
              </Tooltip>
            </Stack>
          </Paper>
          <Box
            ref={viewportRef}
            sx={{
              height: "100%",
              overflow: "auto",
              p: { xs: 2, md: 4 },
              pt: { xs: 8, md: 9 },
            }}
          >
            <Box
              sx={{
                alignItems: "center",
                display: "flex",
                justifyContent: "center",
                minHeight: "100%",
                minWidth: "100%",
                width: "max-content",
              }}
            >
              <Box
                alt={`Enlarged ${alt}`}
                component="img"
                src={detailImage ?? image}
                sx={{
                  display: "block",
                  height: zoom === 1 ? "auto" : `${72 * zoom}vh`,
                  margin: "auto",
                  maxHeight: zoom === 1 ? "72vh" : "none",
                  maxWidth: zoom === 1 ? "100%" : "none",
                  objectFit: "contain",
                  width: "auto",
                }}
              />
            </Box>
          </Box>
        </DialogContent>
      </Dialog>
    </>
  )
}

export default ZoomableCardImage
