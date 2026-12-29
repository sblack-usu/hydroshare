<template>
  <v-dialog v-model="dialogOpen" max-width="760" scrollable>
    <v-card
      class="manage-access-card"
      :class="{ 'is-processing': isProcessing }"
    >
      <div class="dialog-banner"></div>
      <v-card-title class="dialog-header">
        <div class="d-flex align-center" style="gap: 0.6rem">
          <v-icon color="primary">mdi-account-multiple-outline</v-icon>
          <span class="dialog-title">Manage access</span>
        </div>
        <v-spacer></v-spacer>
        <v-btn icon variant="text" size="small" @click="dialogOpen = false">
          <v-icon>mdi-close</v-icon>
        </v-btn>
      </v-card-title>

      <v-divider></v-divider>

      <v-card-text class="dialog-body">
        <div v-if="isLoading" class="text-center py-8">
          <v-progress-circular indeterminate color="primary" />
        </div>

        <template v-else-if="loadError">
          <v-alert type="error" variant="tonal" density="compact">
            {{ loadError }}
          </v-alert>
        </template>

        <template v-else>
          <div class="mb-6">
            <p class="text-body-2 text-medium-emphasis mb-2">
              Share this resource with local users and groups. Owners can grant
              ownership to other users.
            </p>

            <v-expand-transition>
              <ul v-if="showUsageInfo" class="usage-info text-body-2 mt-2">
                <li class="mb-2">
                  <strong>Owners</strong> manage access and publication. The
                  original owner cannot be removed.
                </li>
                <li class="mb-2">
                  <strong>Editors</strong> can edit metadata, upload files and
                  share editing or viewing access.
                </li>
                <li>
                  <strong>Viewers</strong> can read metadata, download files and
                  share viewing access.
                </li>
              </ul>
            </v-expand-transition>

            <v-btn
              size="x-small"
              variant="text"
              color="primary"
              class="ps-0"
              @click="showUsageInfo = !showUsageInfo"
            >
              {{ showUsageInfo ? "Show less" : "Show more" }}
            </v-btn>
          </div>

          <!-- Who has access -->
          <section class="mb-6 field">
            <div class="section-heading">Who has access</div>
            <v-card variant="outlined" border="grey thin">
              <v-table
                density="compact"
                class="access-table"
                :class="{ 'pointer-events-none': isProcessing }"
              >
                <tbody>
                  <tr
                    v-for="(user, index) in users"
                    :key="`${user.user_type}-${user.id}`"
                    :class="{ 'is-loading': user.loading }"
                  >
                    <td>
                      <div class="d-flex align-center" style="gap: 0.75rem">
                        <v-avatar
                          size="40"
                          :color="
                            user.pictureUrl ? undefined : 'grey-lighten-3'
                          "
                          class="user-avatar"
                        >
                          <img v-if="user.pictureUrl" :src="user.pictureUrl" />
                          <v-icon v-else color="grey-darken-1">
                            {{
                              user.user_type === "group"
                                ? "mdi-account-group"
                                : "mdi-account"
                            }}
                          </v-icon>
                        </v-avatar>
                        <div class="user-info">
                          <span class="user-name">{{ user.best_name }}</span>
                          <div
                            v-if="user.user_name"
                            class="user-meta text-caption text-medium-emphasis"
                          >
                            {{ user.user_name }}
                          </div>
                          <div
                            v-else-if="user.user_type === 'group'"
                            class="user-meta text-caption text-medium-emphasis"
                          >
                            Group
                          </div>
                          <div
                            class="d-flex flex-wrap mt-1"
                            style="gap: 0.25rem"
                          >
                            <v-chip
                              v-if="isSelf(user)"
                              size="x-small"
                              color="primary"
                              variant="flat"
                              label
                            >
                              You
                            </v-chip>
                          </div>
                        </div>
                      </div>
                    </td>

                    <td class="text-no-wrap role-cell">
                      <v-menu>
                        <template #activator="{ props: menuProps }">
                          <v-btn
                            v-bind="menuProps"
                            variant="text"
                            size="small"
                            append-icon="mdi-menu-down"
                            class="role-btn"
                            :class="`role-${user.access}`"
                            :disabled="
                              user.loading || published || isProtected(user)
                            "
                          >
                            {{ accessLabel[user.access] || user.access }}
                          </v-btn>
                        </template>
                        <v-list density="compact">
                          <v-list-item
                            :active="user.access === 'view'"
                            :disabled="isRoleDisabled(user, 'view')"
                            @click="onChangeAccess(user, index, 'view')"
                          >
                            <v-list-item-title>Can view</v-list-item-title>
                          </v-list-item>
                          <v-list-item
                            :active="user.access === 'edit'"
                            :disabled="isRoleDisabled(user, 'edit')"
                            @click="onChangeAccess(user, index, 'edit')"
                          >
                            <v-list-item-title>Can edit</v-list-item-title>
                          </v-list-item>
                          <v-list-item
                            v-if="user.user_type === 'user'"
                            :active="user.access === 'owner'"
                            :disabled="isRoleDisabled(user, 'owner')"
                            @click="onChangeAccess(user, index, 'owner')"
                          >
                            <v-list-item-title>Is owner</v-list-item-title>
                          </v-list-item>
                        </v-list>
                      </v-menu>
                    </td>

                    <td class="text-end action-cell">
                      <v-btn
                        v-if="canRemoveRow(user)"
                        icon
                        size="x-small"
                        variant="text"
                        color="error"
                        title="Remove"
                        @click="onRemoveAccess(user, index)"
                      >
                        <v-icon size="16">mdi-close</v-icon>
                      </v-btn>
                    </td>
                  </tr>
                </tbody>
              </v-table>
            </v-card>

            <p v-if="selfAccessLevel !== 'owner'" class="text-caption mt-2">
              Only your own grants and group access are shown.
            </p>
            <v-alert v-if="grantError" type="error" density="compact">{{
              grantError
            }}</v-alert>
          </section>

          <!-- Give access -->
          <section v-if="!published" class="mb-6 field">
            <div class="section-heading">Give access</div>
            <v-card variant="outlined" border="grey thin">
              <v-card-text class="pa-5">
                <v-btn-toggle
                  v-model="inviteTarget"
                  density="compact"
                  mandatory
                  color="primary"
                  variant="outlined"
                  divided
                  class="mb-4"
                >
                  <v-btn value="users" size="small" prepend-icon="mdi-account">
                    Users
                  </v-btn>
                  <v-btn
                    value="groups"
                    size="small"
                    prepend-icon="mdi-account-group"
                  >
                    Groups
                  </v-btn>
                </v-btn-toggle>

                <v-autocomplete
                  v-model="grantTargetId"
                  v-model:search="autocompleteSearch"
                  :items="autocompleteItems"
                  :placeholder="
                    inviteTarget === 'users'
                      ? 'Search by name or username'
                      : 'Search by group name'
                  "
                  :prepend-inner-icon="
                    inviteTarget === 'users'
                      ? 'mdi-account-search'
                      : 'mdi-account-group'
                  "
                  item-title="text"
                  item-value="id"
                  variant="outlined"
                  density="compact"
                  no-data-text="No matching local accounts"
                  hide-details
                  clearable
                  no-filter
                  return-object
                  class="mb-3"
                />

                <div class="d-flex align-center flex-wrap" style="gap: 0.5rem">
                  <v-select
                    v-model="selectedAccess"
                    :items="roleOptions"
                    variant="outlined"
                    density="compact"
                    hide-details
                    style="max-width: 200px"
                  />
                  <v-spacer></v-spacer>
                  <v-btn
                    color="primary"
                    prepend-icon="mdi-plus"
                    variant="flat"
                    :disabled="!grantTargetId || isProcessing"
                    @click="grantAccess"
                  >
                    Add
                  </v-btn>
                </div>
              </v-card-text>
            </v-card>
          </section>

          <!-- Sharing status -->
          <section class="mb-6 field">
            <div class="section-heading">Sharing status</div>
            <v-card variant="outlined" border="grey thin">
              <v-card-text class="pa-5">
                <strong>{{ published ? "Published" : "Private" }}</strong>
                <p class="text-body-2">
                  {{
                    published
                      ? "Everyone can read this resource. Publication freezes metadata and files."
                      : "Only users with access can read this resource. Direct and group grants are independent."
                  }}
                </p>
              </v-card-text>
            </v-card>
          </section>
        </template>
      </v-card-text>

      <v-divider></v-divider>

      <v-card-actions class="dialog-actions">
        <v-spacer></v-spacer>
        <v-btn variant="text" @click="dialogOpen = false">Close</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>

  <!-- Confirm self-demotion as owner -->
  <v-dialog v-model="confirmDemote.open" max-width="500">
    <v-card class="confirm-card">
      <v-card-title class="d-flex align-center" style="gap: 0.5rem">
        <v-icon color="warning">mdi-alert-outline</v-icon>
        Change your access
      </v-card-title>
      <v-divider></v-divider>
      <v-card-text class="pt-4 text-body-2">
        You are removing your own owner privileges. You may not be able to undo
        this change. Continue?
      </v-card-text>
      <v-card-actions>
        <v-spacer></v-spacer>
        <v-btn variant="text" @click="confirmDemote.open = false">Cancel</v-btn>
        <v-btn color="error" variant="flat" @click="confirmDemoteAccept">
          Confirm
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>

  <!-- Confirm remove self -->
  <v-dialog v-model="confirmRemoveSelf.open" max-width="500">
    <v-card class="confirm-card">
      <v-card-title class="d-flex align-center" style="gap: 0.5rem">
        <v-icon color="error">mdi-alert-circle-outline</v-icon>
        Remove your own access
      </v-card-title>
      <v-divider></v-divider>
      <v-card-text class="pt-4 text-body-2">
        Are you sure you want to remove your own access from this resource?
        Other grants may still provide access.
      </v-card-text>
      <v-card-actions>
        <v-spacer></v-spacer>
        <v-btn variant="text" @click="confirmRemoveSelf.open = false">
          Cancel
        </v-btn>
        <v-btn color="error" variant="flat" @click="confirmRemoveSelfAccept">
          Remove
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>

<script setup lang="ts">
interface AccessUser {
  user_type: "user" | "group";
  access: "owner" | "edit" | "view" | "none";
  id: number;
  pictureUrl: string | null;
  best_name: string;
  user_name: string | null;
  loading?: boolean;
  [k: string]: any;
}

const props = withDefaults(
  defineProps<{
    modelValue?: boolean;
    resourceId: string;
  }>(),
  { modelValue: false },
);

const emit = defineEmits(["update:modelValue", "access-updated"]);

const isLoading = ref(false);
const loadError = ref("");

const users = ref<AccessUser[]>([]);
const currentUserId = ref<number | null>(null);
const selfAccessLevel = ref<string | null>(null);
const inviteTarget = ref<"users" | "groups">("users");
const selectedAccess = ref<"view" | "edit" | "owner">("view");
const grantTargetId = ref<{ id: number; text: string } | null>(null);
const autocompleteSearch = ref("");
const isProcessing = ref(false);
const grantError = ref("");
const showUsageInfo = ref(false);
const confirmDemote = ref({
  open: false,
  user: null as AccessUser | null,
  index: -1,
  accessToGrant: "view" as "view" | "edit" | "owner",
});

const confirmRemoveSelf = ref({
  open: false,
  user: null as AccessUser | null,
  index: -1,
});

const accessLabel: Record<string, string> = {
  view: "Can view",
  edit: "Can edit",
  owner: "Is owner",
};

const dialogOpen = computed<boolean>({
  get: () => props.modelValue,
  set: (value: boolean) => {
    emit("update:modelValue", value);
  },
});

const hasOnlyOneOwner = computed<boolean>(
  () => users.value.filter((u) => u.access === "owner").length === 1,
);
const roleOptions = computed(() => {
  const opts: { title: string; value: "view" | "edit" | "owner" }[] = [
    { title: "Can view", value: "view" },
  ];
  if (selfAccessLevel.value === "owner" || selfAccessLevel.value === "edit") {
    opts.push({ title: "Can edit", value: "edit" });
  }
  if (inviteTarget.value === "users" && selfAccessLevel.value === "owner") {
    opts.push({ title: "Is owner", value: "owner" });
  }
  return opts;
});

watch(() => props.modelValue, onDialogToggle);
watch(() => inviteTarget.value, onInviteTargetChange);

type Subject = { id: number; name: string; username?: string };
const published = ref(false);
const protectedId = ref<number>();
const eligible = ref<number[]>([]);
const directory = ref<{ users: Subject[]; groups: Subject[] }>({
  users: [],
  groups: [],
});
const base = "/hsapi/resource/" + props.resourceId + "/";
const levels = { Owner: "owner", Change: "edit", View: "view" } as const;
const autocompleteItems = computed(() => {
  const kind = inviteTarget.value === "users" ? "user" : "group";
  const query = autocompleteSearch.value?.trim().toLowerCase() || "";
  return directory.value[inviteTarget.value]
    .filter((x) =>
      kind === "group"
        ? eligible.value.includes(x.id)
        : x.id !== currentUserId.value,
    )
    .filter(
      (x) => !users.value.some((u) => u.user_type === kind && u.id === x.id),
    )
    .map((x) => ({
      id: x.id,
      text:
        x.username && x.username !== x.name
          ? x.name + " (" + x.username + ")"
          : x.name,
    }))
    .filter((x) => x.text.toLowerCase().includes(query));
});
function onDialogToggle(open: boolean) {
  if (!open) return;
  grantError.value = "";
  selectedAccess.value = "view";
  inviteTarget.value = "users";
  onInviteTargetChange();
  loadData();
}
function onInviteTargetChange() {
  grantTargetId.value = null;
  autocompleteSearch.value = "";
  if (selectedAccess.value === "owner" && inviteTarget.value === "groups") {
    selectedAccess.value = "view";
  }
}

async function read(path: string) {
  const r = await fetch(path);
  if (!r.ok) throw Error("Unable to read access. Check your permissions.");
  return r.json();
}
async function loadData() {
  isLoading.value = true;
  loadError.value = "";
  try {
    const [context, acl] = await Promise.all([
      read("/api/resources/" + props.resourceId + "/sharing"),
      read(base + "access/"),
    ]);
    directory.value = context;
    currentUserId.value = context.current;
    selfAccessLevel.value = levels[context.role];
    protectedId.value = context.protected;
    eligible.value = context.eligible;
    published.value = context.published;
    users.value = (["user", "group"] as const).flatMap((kind) => {
      const list = kind === "user" ? "users" : "groups";
      return acl[list].map((grant) => {
        const id = grant[kind];
        const target = directory.value[list].find((x) => x.id === id);
        return {
          id,
          user_type: kind,
          best_name: target?.name || kind + " #" + id,
          user_name:
            target?.username !== target?.name ? target?.username : null,
          pictureUrl: null,
          access: levels[grant.privilege],
        };
      });
    });
  } catch (e) {
    loadError.value = e.message;
  } finally {
    isLoading.value = false;
  }
}
function isSelf(user: AccessUser) {
  return user.user_type === "user" && user.id === currentUserId.value;
}
function isProtected(user: AccessUser) {
  return (
    user.user_type === "user" &&
    user.access === "owner" &&
    (user.id === protectedId.value || hasOnlyOneOwner.value)
  );
}
function isRoleDisabled(user: AccessUser, role: string) {
  return (
    published.value ||
    isProtected(user) ||
    (user.user_type === "group" &&
      (!eligible.value.includes(user.id) || role === "owner")) ||
    (selfAccessLevel.value !== "owner" &&
      !(isSelf(user) && user.access === "edit" && role === "view"))
  );
}
function canRemoveRow(user: AccessUser) {
  return (
    !published.value &&
    !isProtected(user) &&
    (selfAccessLevel.value === "owner" || isSelf(user))
  );
}
function onChangeAccess(
  user: AccessUser,
  index: number,
  accessToGrant: "view" | "edit" | "owner",
) {
  if (user.access === accessToGrant) return;
  if (
    user.user_type === "user" &&
    user.id === currentUserId.value &&
    user.access === "owner"
  ) {
    confirmDemote.value = { open: true, user, index, accessToGrant };
  } else {
    changeAccess(user, index, accessToGrant);
  }
}

function confirmDemoteAccept() {
  const { user, index, accessToGrant } = confirmDemote.value;
  confirmDemote.value.open = false;
  if (user) changeAccess(user, index, accessToGrant);
}

function onRemoveAccess(user: AccessUser, index: number) {
  if (isSelf(user)) {
    confirmRemoveSelf.value = { open: true, user, index };
  } else {
    removeAccess(user, index);
  }
}

function confirmRemoveSelfAccept() {
  const { user, index } = confirmRemoveSelf.value;
  confirmRemoveSelf.value.open = false;
  if (user) removeAccess(user, index);
}

function changeAccess(user: AccessUser, _index: number, role: string) {
  if (!isRoleDisabled(user, role)) update(user.user_type, user.id, role);
}
function removeAccess(user: AccessUser, _index: number) {
  if (canRemoveRow(user)) update(user.user_type, user.id, "none");
}
function grantAccess() {
  if (
    !grantTargetId.value ||
    !roleOptions.value.some((o) => o.value === selectedAccess.value)
  )
    return;
  update(
    inviteTarget.value === "users" ? "user" : "group",
    grantTargetId.value.id,
    selectedAccess.value,
  );
}
async function update(kind: string, id: number, role: string) {
  if (isProcessing.value || published.value) return;
  grantError.value = "";
  isProcessing.value = true;
  try {
    const response = await fetch(
      base + "share/" + role + "/" + kind + "/" + id + "/",
      { method: "POST" },
    );
    if (!response.ok)
      throw Error((await response.json()).detail || "Could not update access.");
    if (kind === "user" && id === currentUserId.value) {
      location.reload();
      return;
    }
    onInviteTargetChange();
    selectedAccess.value = "view";
    await loadData();
    emit("access-updated");
  } catch (e) {
    grantError.value = e.message;
  } finally {
    isProcessing.value = false;
  }
}
</script>

<style lang="scss" scoped>
$accent: #4bb5c1;
$border-soft: rgba(0, 0, 0, 0.08);

.manage-access-card {
  border-radius: 12px !important;
  overflow: hidden;
}

.manage-access-card.is-processing {
  pointer-events: none;
}

.dialog-banner {
  height: 6px;
  background: linear-gradient(135deg, #4bb5c1 0%, #2a7c87 100%);
}

.dialog-header {
  display: flex;
  align-items: center;
  padding: 1rem 1.25rem;
  background: #fff;
}

.dialog-title {
  font-size: 1.05rem;
  font-weight: 600;
  letter-spacing: 0.01em;
  color: rgba(0, 0, 0, 0.87);
}

.dialog-body {
  padding: 1.5rem 1.25rem !important;
}

.dialog-actions {
  padding: 0.5rem 1rem;
}

.section-heading {
  color: $accent;
  font-size: 0.85rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  padding-bottom: 0.4rem;
  margin-bottom: 0.75rem;
  border-bottom: 2px solid #e0e0e0;
}

.field :deep(.v-card) {
  border-color: $border-soft !important;
}

.usage-info {
  padding-left: 1.25rem;
  color: rgba(0, 0, 0, 0.7);

  li {
    margin-bottom: 0.5rem;
  }
}

.access-table {
  background: transparent;
}

.access-table :deep(td) {
  border-bottom: 1px solid $border-soft !important;
  padding-top: 0.65rem !important;
  padding-bottom: 0.65rem !important;
}

.access-table :deep(tr:last-child td) {
  border-bottom: none !important;
}

.access-table tr.is-loading {
  opacity: 0.55;
}

.user-avatar {
  border: 1px solid #fff;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
  flex-shrink: 0;
}

.user-info {
  min-width: 0;
}

.user-name {
  font-size: 0.875rem;
  font-weight: 500;
  color: rgba(0, 0, 0, 0.87);
  text-decoration: none;
  line-height: 1.3;

  &:hover {
    color: $accent;
    text-decoration: underline;
  }
}

.user-meta {
  line-height: 1.3;
}

.role-cell {
  width: 140px;
}

.action-cell {
  width: 80px;
}

.role-btn {
  &.v-btn--disabled { opacity: 1; }
  &.v-btn--disabled :deep(.v-btn__append) { display: none; }
  text-transform: none;
  font-weight: 500;
  letter-spacing: 0;

  &.role-owner :deep(.v-btn__content) {
    color: #166b76;
  }

  &.role-edit :deep(.v-btn__content) {
    color: rgba(0, 0, 0, 0.75);
  }

  &.role-view :deep(.v-btn__content) {
    color: rgba(0, 0, 0, 0.6);
  }
}

.visibility-label {
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: rgba(0, 0, 0, 0.55);
}

.visibility-toggle :deep(.v-btn) {
  text-transform: none;
  letter-spacing: 0;
  font-weight: 500;
}

.visibility-toggle :deep(.v-btn--active) {
  background-color: rgba(75, 181, 193, 0.1);
  color: $accent;
}

.sharing-options {
  border-top: 1px solid $border-soft;
  padding-top: 0.75rem;
}

.sharing-option {
  margin-bottom: 0.75rem;

  &:last-child {
    margin-bottom: 0;
  }
}

.sharing-hint {
  font-size: 0.75rem;
  color: rgba(0, 0, 0, 0.55);
  margin-left: 2rem;
  line-height: 1.4;
}

.confirm-card {
  border-radius: 12px;
}

.pointer-events-none {
  pointer-events: none;
}
</style>
