<template>
  <!-- Adapted from groups-nav, find-groups, create-group-modal and group-members. -->
  <div class="d-flex flex-wrap align-center ga-2 my-4">
    <v-btn variant="outlined" prepend-icon="mdi-magnify" @click="browse"
      >Find Groups</v-btn
    >
    <v-btn
      v-if="selected"
      variant="text"
      prepend-icon="mdi-account-group"
      @click="open(selected.id)"
      >Group details</v-btn
    >
    <v-spacer />
    <v-btn color="primary" prepend-icon="mdi-plus" @click="create"
      >Create Group</v-btn
    >
  </div>
  <v-dialog v-model="active" max-width="780" scrollable>
    <v-card>
      <v-card-title class="d-flex align-center">
        <v-btn
          v-if="mode !== 'list'"
          icon="mdi-arrow-left"
          variant="text"
          aria-label="Find Groups"
          @click="browse"
        />
        <span class="text-truncate">{{
          mode === "list"
            ? "Find Groups"
            : mode === "create"
              ? "Create Group"
              : group?.name
        }}</span>
        <v-spacer />
        <v-btn
          icon="mdi-close"
          variant="text"
          aria-label="Close groups"
          @click="active = false"
        />
      </v-card-title>
      <v-progress-linear v-if="busy" indeterminate />
      <v-card-text>
        <v-alert v-if="error" type="warning" class="mb-3">{{ error }}</v-alert>
        <template v-if="mode === 'list'">
          <v-text-field
            label="Search groups"
            v-model="query"
            prepend-inner-icon="mdi-magnify"
            clearable
            variant="outlined"
            density="compact"
            hide-details
          />
          <v-chip-group v-model="filter" mandatory color="primary">
            <v-chip
              v-for="f in [
                'All groups',
                'My Groups',
                'Invitations',
                'Requested',
              ]"
              :key="f"
              :value="f"
              >{{ f }}</v-chip
            >
          </v-chip-group>
          <v-list lines="two">
            <v-list-item
              v-for="g in filtered"
              :key="g.id"
              :title="g.name"
              :subtitle="g.description || g.privacy"
              @click="open(g.id)"
            >
              <template #prepend
                ><img src="/img/groups.png" width="32" alt="" class="mr-3"
              /></template>
              <template #append
                ><v-chip size="small">{{
                  g.role ||
                  (g.invited
                    ? "Invited"
                    : g.requested
                      ? "Requested"
                      : g.privacy)
                }}</v-chip></template
              >
            </v-list-item>
          </v-list>
          <p v-if="!filtered.length && !busy">No matching groups.</p>
        </template>
        <form
          v-else-if="mode === 'create' || mode === 'edit'"
          @submit.prevent="save"
        >
          <v-text-field
            v-if="mode === 'create'"
            v-model="form.name"
            label="Group Name"
            required
            maxlength="150"
          />
          <v-text-field
            v-model="form.purpose"
            label="Purpose"
            maxlength="500"
          />
          <v-textarea
            v-model="form.description"
            label="About this group"
            rows="2"
            required
            maxlength="3000"
          />
          <v-radio-group
            v-model="form.privacy"
            label="Privacy"
            density="compact"
          >
            <v-radio
              label="Public · Local users can find this group and see its members"
              value="public"
            />
            <v-radio
              label="Discoverable · Hide the membership list from nonmembers"
              value="discoverable"
            />
            <v-radio
              label="Private · Only members and invitees can find this group"
              value="private"
            />
          </v-radio-group>
          <v-checkbox
            v-model="form.auto_approve"
            :disabled="form.privacy === 'private'"
            label="Auto approve membership"
            density="compact"
            hide-details
          />
          <v-checkbox
            v-model="form.requires_explanation"
            :disabled="form.privacy === 'private'"
            label="Require explanation when requesting membership"
            density="compact"
            hide-details
          />
          <v-checkbox
            v-model="form.shareable"
            label="Allow managers to promote members to manager"
            density="compact"
            hide-details
          />
          <p class="my-3">
            {{
              form.privacy === "private"
                ? "Private groups require invitations. Saving closes pending applications."
                : form.auto_approve
                  ? "Anyone who joins gains access to all resources shared with the group."
                  : "Owners review requests to join."
            }}
          </p>
          <v-btn type="submit" color="primary" :disabled="busy">{{
            mode === "create" ? "Create" : "Save settings"
          }}</v-btn>
        </form>
        <template v-else-if="group">
          <div class="d-flex align-center flex-wrap ga-2 mb-3">
            <v-chip>{{ group.privacy }}</v-chip
            ><v-chip v-if="group.role">{{ group.role }}</v-chip>
            <v-spacer />
            <v-btn v-if="owner" variant="outlined" @click="edit"
              >Edit group</v-btn
            >
            <v-btn
              v-if="group.role"
              variant="text"
              @click="
                emit('select', group.id);
                active = false;
              "
              >Group resources</v-btn
            >
            <v-btn
              v-if="group.role"
              variant="text"
              color="error"
              @click="remove(account.current)"
              >Leave group</v-btn
            >
          </div>
          <h3>{{ group.purpose }}</h3>
          <p class="mb-4">{{ group.description }}</p>
          <template v-if="!group.role && !group.pending.length">
            <v-textarea
              v-if="group.requires_explanation"
              v-model="reason"
              label="Why would you like to join?"
              rows="2"
              maxlength="300"
            />
            <v-btn
              color="primary"
              :disabled="busy || (group.requires_explanation && !reason.trim())"
              @click="act('/requests', 'POST', { explanation: reason })"
              >{{
                group.auto_approve ? "Join group" : "Request to join"
              }}</v-btn
            >
          </template>
          <template v-if="owner">
            <div class="d-flex ga-2 align-center mb-4">
              <v-autocomplete
                v-model="invite"
                label="Local user"
                density="compact"
                variant="outlined"
                hide-details
                :items="eligible"
                item-title="username"
                item-value="id"
              />
              <v-btn
                :disabled="!invite || busy"
                color="primary"
                @click="act('/requests', 'POST', { invite })"
                >Invite People</v-btn
              >
            </div>
          </template>
          <h3 v-if="group.pending.length" class="mt-3">Pending membership</h3>
          <div
            v-for="r in group.pending"
            :key="r.id"
            class="d-flex align-center ga-2 flex-wrap my-2"
          >
            <span
              >{{ r.invitation ? "Invitation" : "Request" }} · {{ r.name }}
              {{ r.explanation }}</span
            ><v-spacer />
            <v-btn
              v-if="r.invitation ? !owner : owner"
              color="primary"
              @click="resolve(r, true)"
              >Accept</v-btn
            >
            <v-btn variant="text" @click="resolve(r, false)">{{
              r.invitation === owner ? "Withdraw" : "Decline"
            }}</v-btn>
          </div>
          <h3 class="mt-5">Members</h3>
          <v-table v-if="group.members"
            ><thead>
              <tr>
                <th>User</th>
                <th>Role</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="m in group.members" :key="m.id">
                <td>{{ m.name }}</td>
                <td>{{ m.role }}</td>
                <td>
                  <v-menu
                    v-if="
                      owner ||
                      (group.role === 'Manager' &&
                        group.shareable &&
                        (m.role === 'Member' || m.id === account.current))
                    "
                  >
                    <template #activator="{ props }"
                      ><v-btn
                        v-bind="props"
                        variant="text"
                        size="small"
                        append-icon="mdi-menu-down"
                        >Change role</v-btn
                      ></template
                    >
                    <v-list
                      ><v-list-item
                        v-for="role in choices(m)"
                        :key="role"
                        :title="role"
                        @click="act('/members/' + m.id, 'PUT', { role })"
                    /></v-list>
                  </v-menu>
                  <v-btn
                    v-if="owner && m.id !== account.current"
                    variant="text"
                    size="small"
                    color="error"
                    @click="remove(m.id)"
                    >Remove</v-btn
                  >
                </td>
              </tr>
            </tbody>
          </v-table>
          <p v-else>Membership is visible only to group members.</p>
        </template>
      </v-card-text>
    </v-card>
  </v-dialog>
</template>
<script setup lang="ts">
import { ref, computed } from "vue";
const props = defineProps<{ account: any; selected?: any }>();
const emit = defineEmits(["select", "updated"]);
const active = ref(false),
  busy = ref(false),
  error = ref(""),
  mode = ref("list"),
  query = ref(""),
  filter = ref("All groups");
const items = ref<any[]>([]),
  group = ref<any>(),
  form = ref<any>({}),
  invite = ref<number | null>(null),
  reason = ref("");
const owner = computed(() => group.value?.role === "Owner");
const filtered = computed(() =>
  items.value.filter(
    (g) =>
      (g.name + " " + g.description + " " + g.purpose)
        .toLowerCase()
        .includes((query.value || "").toLowerCase()) &&
      (filter.value === "My Groups"
        ? g.role
        : filter.value === "Invitations"
          ? g.invited
          : filter.value === "Requested"
            ? g.requested
            : true),
  ),
);
const eligible = computed(() =>
  props.account.users.filter(
    (u) =>
      !group.value.members?.some((m) => m.id === u.id) &&
      !group.value.pending.some((r) => r.user === u.id),
  ),
);
function choices(m: any) {
  return (
    owner.value
      ? ["Owner", "Manager", "Member"]
      : m.id === props.account.current
        ? ["Member"]
        : ["Manager"]
  ).filter((r) => r !== m.role);
}
async function request(path = "", method = "GET", body?: any) {
  const res = await fetch("/api/groups" + path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const detail = (await res.json()).detail;
    throw Error(
      typeof detail === "string" ? detail : "Check the group fields.",
    );
  }
  return res.status === 204 ? null : res.json();
}
async function run(fn: () => Promise<void>) {
  if (busy.value) return;
  active.value = true;
  busy.value = true;
  error.value = "";
  try {
    await fn();
  } catch (e: any) {
    error.value = e.message;
  } finally {
    busy.value = false;
  }
}
async function list() {
  mode.value = "list";
  query.value = "";
  filter.value = "All groups";
  items.value = [];
  items.value = await request();
}
function browse() {
  run(list);
}
async function show(id: number) {
  invite.value = null;
  reason.value = "";
  group.value = await request("/" + id);
  mode.value = "detail";
}
function open(id: number) {
  run(() => show(id));
}
function create() {
  active.value = true;
  mode.value = "create";
  form.value = { privacy: "private", shareable: true };
  error.value = "";
}
function edit() {
  const {
    description,
    purpose,
    privacy,
    requires_explanation,
    auto_approve,
    shareable,
  } = group.value;
  form.value = {
    description,
    purpose,
    privacy,
    requires_explanation,
    auto_approve,
    shareable,
  };
  mode.value = "edit";
}
function save() {
  run(async () => {
    group.value = await request(
      mode.value === "create" ? "" : "/" + group.value.id,
      mode.value === "create" ? "POST" : "PUT",
      form.value,
    );
    mode.value = "detail";
    invite.value = null;
    emit("updated");
    emit("select", group.value.id);
  });
}
function act(path: string, method: string, body?: any, exit = false) {
  run(async () => {
    const id = group.value.id;
    await request("/" + id + path, method, body);
    emit("updated");
    if (exit) await list();
    else await show(id);
  });
}
function resolve(r: any, accept: boolean) {
  act(
    "/requests/" + r.id,
    "POST",
    { accept },
    !owner.value && r.invitation && !accept,
  );
}
function remove(id: number) {
  if (
    confirm(
      id === props.account.current
        ? "Leave this group?"
        : "Remove this member and their group access?",
    )
  )
    act("/members/" + id, "DELETE", undefined, id === props.account.current);
}
</script>
