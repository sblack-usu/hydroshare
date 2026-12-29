<template>
  <div id="uppy" class="hs-uppy-dashboard"></div>
</template>

<script setup lang="ts">
import Uppy from "@uppy/core";
import Dashboard from "@uppy/dashboard";
import AwsS3 from "@uppy/aws-s3";
import { buildUploadKey } from "./upload-key";
import {
  DEFAULT_UPLOAD_LIMITS,
  formatFileSize,
  maxUploadSize,
  uploadHelpText,
  type UploadLimits,
} from "./upload-limits";
import "@uppy/core/css/style.min.css";
import "@uppy/dashboard/css/style.min.css";
import { computed, ref, onMounted, onUnmounted } from "vue";
function cookieUploadPartBytes({
  signature: { url, expires, headers, method = "PUT" },
  body,
  size = (body as Blob).size,
  onProgress,
  onComplete,
  signal,
}: any): Promise<any> {
  if (url == null) {
    return Promise.reject(new Error("Cannot upload to an undefined URL"));
  }
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open(method, url, true);
    xhr.withCredentials = true;
    if (headers) {
      Object.keys(headers).forEach((key) => {
        xhr.setRequestHeader(key, headers[key]);
      });
    }
    xhr.responseType = "text";
    if (typeof expires === "number") {
      xhr.timeout = expires * 1000;
    }
    function onabort() {
      xhr.abort();
    }
    function cleanup() {
      signal?.removeEventListener("abort", onabort);
    }
    signal?.addEventListener("abort", onabort);
    xhr.upload.addEventListener("progress", (ev) => {
      onProgress?.(ev);
    });
    xhr.addEventListener("abort", () => {
      cleanup();
      reject(new DOMException("Aborted", "AbortError"));
    });
    xhr.addEventListener("timeout", () => {
      cleanup();
      reject(new Error("Request has expired"));
    });
    xhr.addEventListener("load", () => {
      cleanup();
      if (xhr.status < 200 || xhr.status >= 300) {
        const error = new Error("Non 2xx") as Error & { source: unknown };
        error.source = xhr;
        reject(error);
        return;
      }
      onProgress?.({ loaded: size, lengthComputable: true });
      const etag = xhr.getResponseHeader("ETag") ?? "";
      onComplete?.(etag);
      resolve({ ETag: etag });
    });
    xhr.addEventListener("error", () => {
      cleanup();
      const error = new Error("Unknown error") as Error & { source: unknown };
      error.source = xhr;
      reject(error);
    });
    xhr.send(body);
  });
}
let uppyInstance: Uppy | null = null;
const props = withDefaults(
  defineProps<{
    uploadPrefix: string;
    limits?: UploadLimits;
    availableQuota?: number | null;
  }>(),
  { limits: () => DEFAULT_UPLOAD_LIMITS, availableQuota: null },
);
const restrictedSize = computed(() =>
  maxUploadSize(props.limits, props.availableQuota),
);
function onBeforeFileAdded(file: any, files: Record<string, any>): boolean {
  if (Object.hasOwn(files, file.id)) {
    return false;
  }
  const pending = Object.values(files).filter(
    (f: any) => !f.progress?.uploadComplete,
  );

  if (!file.isRemote) {
    const pendingLocal = pending.filter((f: any) => !f.isRemote).length;
    if (pendingLocal >= props.limits.maxNumberOfFiles) {
      uppyInstance?.info(
        `You can upload at most ${props.limits.maxNumberOfFiles} files at a time.`,
        "error",
        5000,
      );
      return false;
    }
  }

  if (props.availableQuota !== null) {
    const pendingBytes = pending.reduce(
      (acc: number, f: any) => acc + (f.size || 0),
      0,
    );
    if (pendingBytes + (file.size || 0) > props.availableQuota) {
      uppyInstance?.info(
        `${file.name} exceeds the remaining quota of ${formatFileSize(props.availableQuota)}.`,
        "error",
        5000,
      );
      return false;
    }
  }
  return true;
}

const emit = defineEmits(["file-uploaded"]);

const selectedFolder = ref<string | null>(null);

// Method to expose the Uppy instance
function getUppyInstance(): Uppy | null {
  return uppyInstance;
}

// Add files through the component
function addFile(fileData: any): string | null {
  if (uppyInstance) {
    try {
      return uppyInstance.addFile(fileData);
    } catch (error) {
      console.error("Error adding file to Uppy:", error);
      return null;
    }
  }
  return null;
}

function upload(): Promise<void> {
  if (uppyInstance) {
    return uppyInstance.upload();
  }
  return Promise.reject(new Error("Uppy instance not available"));
}

/** Opens the upload modal with `folderPath` as the destination ("" = root). */
function openDashboard(folderPath: string) {
  if (!uppyInstance) {
    return;
  }
  selectedFolder.value = folderPath || null;
  uppyInstance.setMeta({
    existing_path_in_resource: folderPath || undefined,
  });
  uppyInstance.getPlugin("Dashboard")?.openModal();
}

defineExpose({ getUppyInstance, addFile, upload, openDashboard });

onMounted(() => {
  initializeUppy();
});

onUnmounted(() => {
  uppyInstance?.destroy();
  uppyInstance = null;
});
function initializeUppy() {
  uppyInstance = new Uppy({
    id: "uppy",
    autoProceed: false,
    restrictions: {
      maxFileSize: restrictedSize.value,
      minFileSize: 1,
      maxNumberOfFiles: props.limits.maxNumberOfFiles,
    },
    onBeforeFileAdded,
    onBeforeUpload: (files) => {
      const basePrefix = "";
      Object.keys(files).forEach((fileId) => {
        const file = files[fileId];

        if (!file.meta.dynamic_key) {
          file.meta.dynamic_key = buildUploadKey(
            basePrefix,
            file.meta.existing_path_in_resource || selectedFolder.value,
            file.name,
          );
        }
      });
      return files;
    },
  }).use(Dashboard, {
    inline: false,
    // `true` puts `height: 100vh` on <body>, collapsing the host iframe.
    disablePageScrollWhenModalOpen: false,
    fileManagerSelectionType: "both",
    target: "#uppy",
    showProgressDetails: true,
    width: "100%",
    note: uploadHelpText(props.limits, props.availableQuota),
  });

  uppyInstance
    .use(AwsS3, {
      shouldUseMultipart: false,
      getUploadParameters: async (file: any) => {
        const objectPath = String(file.meta.dynamic_key)
          .split("/")
          .map(encodeURIComponent)
          .join("/");
        return {
          method: "PUT",
          url: location.origin + props.uploadPrefix + objectPath,
          fields: {},
          headers: { "Content-Type": "application/octet-stream" },
        };
      },
      uploadPartBytes: cookieUploadPartBytes,
    })
    .on("complete", (result) => {
      for (const file of result.successful || []) emit("file-uploaded", file);
    });
}
</script>
