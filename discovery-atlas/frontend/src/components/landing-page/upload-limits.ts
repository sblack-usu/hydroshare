/** Upload limits for a resource. `remainingQuota` is `null` when quota is not enforced. */
export interface UploadLimits {
  maxFileSize: number;
  maxNumberOfFiles: number;
  remainingQuota: number | null;
}

export const DEFAULT_UPLOAD_LIMITS: UploadLimits = {
  maxFileSize: 10 * 1024 ** 2,
  maxNumberOfFiles: 50,
  remainingQuota: null,
};

export function formatFileSize(bytes: number): string {
  if (bytes < 1024) {
    return `${bytes} ${bytes === 1 ? "byte" : "bytes"}`;
  }
  const units = ["KB", "MB", "GB", "TB", "PB"];
  let value = bytes / 1024;
  let unit = 0;
  while (value >= 1024 && unit < units.length - 1) {
    value /= 1024;
    unit++;
  }
  return `${value.toFixed(1)} ${units[unit]}`;
}

/** Largest single file that can be uploaded right now. */
export function maxUploadSize(limits: UploadLimits, quota: number | null) {
  return quota === null
    ? limits.maxFileSize
    : Math.min(limits.maxFileSize, quota);
}

export function uploadHelpText(limits: UploadLimits, quota: number | null) {
  if (quota !== null && quota <= 0) {
    return "Uploads are disabled because the quota holder of this resource has no remaining quota.";
  }
  const sizeText = `Upload files up to ${formatFileSize(limits.maxFileSize)} in size by dragging & dropping.`;
  return quota === null
    ? sizeText
    : `${sizeText} Remaining quota: ${formatFileSize(quota)}.`;
}
