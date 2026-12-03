/** The server's upload limits, checked early so people get a clear answer at once. */
export const IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp'];
export const VIDEO_TYPE = 'video/mp4';
const MAX_IMAGE_BYTES = 5 * 1024 * 1024;
const MAX_VIDEO_BYTES = 50 * 1024 * 1024;
const MAX_ITEMS = { image: 5, video: 1 };

export type MediaCounts = Record<'image' | 'video', number>;

export const kindOf = (file: File) => (file.type === VIDEO_TYPE ? 'video' : 'image');

const isAcceptable = (file: File) => {
  if (IMAGE_TYPES.includes(file.type)) return file.size <= MAX_IMAGE_BYTES;
  return file.type === VIDEO_TYPE && file.size <= MAX_VIDEO_BYTES;
};

const isSameFile = (a: File, b: File) =>
  a.name === b.name && a.size === b.size && a.lastModified === b.lastModified;

/** Sorts newly chosen files into those to add and those to turn away. */
export function chooseFiles(files: File[], used: MediaCounts, waiting: File[]) {
  const room = { image: MAX_ITEMS.image - used.image, video: MAX_ITEMS.video - used.video };
  const accepted: File[] = [];
  const unsupported: string[] = [];
  const overLimit: string[] = [];

  for (const file of files) {
    if (!isAcceptable(file)) unsupported.push(file.name);
    // Choosing the same file again must not add it twice.
    else if (![...waiting, ...accepted].some((other) => isSameFile(file, other))) {
      if (room[kindOf(file)] > 0) {
        room[kindOf(file)] -= 1;
        accepted.push(file);
      } else overLimit.push(file.name);
    }
  }
  return { accepted, unsupported, overLimit };
}
