import api from "./api"
import { ScanResponse } from "../types/scan"

export const uploadImage = async (file: File): Promise<ScanResponse> => {
  const formData = new FormData()
  formData.append("file", file)

  const { data } = await api.post<ScanResponse>("/image-upload", formData)

  return data
}
