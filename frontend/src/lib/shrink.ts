/**
 * Phone photos are often larger than the 4 MB the hosting platform accepts. This re-encodes an oversized PHOTO (never a PDF)
 * as a colour JPEG with a smaller pixel size so it fits. It is a transport step only: colours and the white background are
 * kept, no filter, grayscale or sharpening is applied, and the model later resizes the picture to 224x224 itself, so the
 * line irregularities it can use are far coarser than this.
 */
export async function fitUnderLimit(file: File, maxBytes: number): Promise<{ file: File; shrunk: boolean }> {
  if (file.size <= maxBytes || !file.type.startsWith('image/')) return { file, shrunk: false }
  const bitmap = await createImageBitmap(file, { imageOrientation: 'from-image' })
  for (const [side, quality] of [[3000, 0.92], [2600, 0.9], [2200, 0.88], [1800, 0.85], [1500, 0.8]] as const) {
    const scale = Math.min(1, side / Math.max(bitmap.width, bitmap.height))
    const canvas = document.createElement('canvas')
    canvas.width = Math.round(bitmap.width * scale); canvas.height = Math.round(bitmap.height * scale)
    const ctx = canvas.getContext('2d')!
    ctx.fillStyle = '#ffffff'; ctx.fillRect(0, 0, canvas.width, canvas.height)   // transparent areas become paper-white
    ctx.drawImage(bitmap, 0, 0, canvas.width, canvas.height)
    const blob: Blob | null = await new Promise((res) => canvas.toBlob(res, 'image/jpeg', quality))
    if (blob && blob.size <= maxBytes) {
      bitmap.close()
      return { file: new File([blob], file.name.replace(/\.[^.]+$/, '') + '.jpg', { type: 'image/jpeg' }), shrunk: true }
    }
  }
  bitmap.close()
  return { file, shrunk: false }   // could not fit: the caller shows the size message
}
