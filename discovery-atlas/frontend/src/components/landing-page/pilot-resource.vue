<template>
  <div class="app-shell">
    <PilotToc v-if="data" :items="tocItems" />
    <div class="app-content">
      <v-container :fluid="$vuetify.display.mdAndDown">
        <v-alert v-if="accessRequired" type="info" class="mb-4">
          <template v-if="signedOut">
            Sign in with an account that has access to this resource.
            <v-btn class="ma-2" variant="outlined" @click="signIn">Sign in to view</v-btn>
          </template>
          <template v-else>This resource does not exist or your account does not have access.</template>
          <router-link to="/">Return to Discover</router-link>
        </v-alert>
        <v-alert v-else-if="error" type="warning" class="mb-4">{{ error }}</v-alert>
        <v-skeleton-loader v-if="!data && !error && !accessRequired" type="card" />
        <template v-if="data">
          <div id="overview" class="resource-header mb-6">
            <h1 class="text-h5 font-weight-bold flex-grow-1 ma-0 mb-2">
              {{ data.name }}
            </h1>
            <div class="d-flex flex-wrap align-center ga-3">
              <img
                :src="
                  contentTypeLogos[data.additionalType] ||
                  contentTypeLogos.CompositeResource
                "
                alt="Resource"
                class="resource-type-icon flex-shrink-0"
              />
              <v-chip
                v-if="data.creativeWorkStatus"
                size="small"
                :color="getStatusColor(data.creativeWorkStatus.name)"
                variant="flat"
                label
                >{{ data.creativeWorkStatus.name }}</v-chip
              >
              <span class="text-body-2 text-medium-emphasis">{{
                data.identifier
              }}</span>
              <v-spacer />
              <v-btn
                v-if="!editing && data.pilotEditable !== false && !data.partial"
                size="small"
                color="primary"
                prepend-icon="mdi-pen"
                variant="outlined"
                :disabled="busy"
                @click="edit"
                >Edit metadata</v-btn
              >
              <template v-if="editing">
                <v-btn
                  size="small"
                  variant="outlined"
                  prepend-icon="mdi-arrow-left"
                  :disabled="busy"
                  @mousedown.prevent @click="editing = false"
                  >Back</v-btn
                >
                <SaveButton size="small" label="Save" :errors="[]" :is-valid="true"
                  :is-submitting="busy" @mousedown.prevent @click="save" />
              </template>
            </div>
            <p
              v-if="data.partial || data.pilotEditable === false"
              class="text-body-2 mt-3"
            >
              {{
                data.partial
                  ? "Partial preview. Editing is unavailable."
                  : "Only private, unpublished and editable resources can be edited."
              }}
            </p>
          </div>
          <div v-if="!editing && (role==='owner' || data.creativeWorkStatus.name!=='Published')" class="d-flex flex-wrap ga-2 mb-4">
            <v-btn size="small" prepend-icon="mdi-account-multiple" variant="outlined" @click="showManageAccess=true">Manage access</v-btn>
            <cd-manage-access v-model="showManageAccess" :resource-id="rid" />
            <v-btn v-if="role==='owner' && data.creativeWorkStatus.name!=='Published'" size="small" variant="outlined" @click="publish">Publish with {{mode}} DOI</v-btn>
            <span>{{message}}</span>
          </div>
          <v-divider style="flex: none"></v-divider>

          <v-select
            v-if="tocItems.length"
            class="mobile-toc mt-4"
            :items="tocItems"
            item-title="text"
            item-value="to"
            density="compact"
            variant="outlined"
            hide-details
            prepend-inner-icon="mdi-format-list-bulleted"
            label="Jump to section"
            :model-value="null"
            @update:model-value="scrollToSection"
          >
            <template #item="{ props, item }">
              <v-list-item
                v-bind="props"
                :class="{
                  'ps-8': item.raw.level && item.raw.level >= 4,
                }"
              />
            </template>
          </v-select>

          <div class="d-flex flex-column flex-lg-row mt-6 single-col-layout">
            <v-container
              class="page-content pa-0"
              :class="{ 'is-sm': $vuetify.display.mdAndDown }"
              fluid
            >
              <template v-if="editing">
                <div v-bind="headingAttr" id="details">Resource details</div>
                <p class="mb-4 text-body-2">
                  Save to update the authored metadata in object storage.
                </p>
                <div @input.capture="recordInput" :inert="busy">
                  <section
                    v-for="group in mainGroups"
                    :key="group.id"
                    :id="group.id"
                    class="mb-6 field"
                  >
                    <div v-if="group.label" v-bind="headingAttr">
                      {{ group.label }}
                    </div>
                    <cz-form
                      :model-value="project(group.keys)"
                      :schema="group.schema"
                      :uischema="group.layout"
                      :config="formConfig"
                      @update:model-value="updateFields(group.keys, $event)"
                    />
                  </section>
                </div>
                <div class="d-flex justify-end ga-3 my-4">
                  <v-btn
                    variant="outlined"
                    :disabled="busy"
                    @mousedown.prevent @click="editing = false"
                    >Cancel</v-btn
                  >
                  <v-btn :loading="busy" color="primary" @mousedown.prevent @click="save"
                    >Save metadata</v-btn
                  >
                </div>
              </template>
              <template v-else>
                <v-card
                  id="details"
                  variant="outlined"
                  class="mb-6 details-card"
                >
                  <v-card-text class="pa-5">
                    <v-row :no-gutters="$vuetify.display.smAndDown">
                      <v-col cols="12" sm="6" class="dataset-info">
                        <div v-bind="infoLabelAttr">Authors:</div>

                        <div v-bind="infoValueAttr">
                          <CdAuthorProfile
                            v-for="(creator, index) in data.creator"
                            :key="index"
                            :creator="creator"
                          />
                          <span v-if="!data.creator?.length">—</span>
                        </div>
                        <template v-if="data.publisher?.name">
                          <div v-bind="infoLabelAttr">Publisher:</div>
                          <div v-bind="infoValueAttr">
                            {{ data.publisher.name }}
                          </div>
                        </template>
                        <template v-if="data.inLanguage">
                          <div v-bind="infoLabelAttr">Language:</div>
                          <div v-bind="infoValueAttr">
                            {{ data.inLanguage }}
                          </div>
                        </template>
                        <div v-bind="infoLabelAttr">Files:</div>
                        <div v-bind="infoValueAttr">{{ fileCount ?? "—" }}</div>
                      </v-col>
                      <v-col cols="12" sm="6" class="dataset-info">
                        <template
                          v-for="(label, field) in {
                            dateCreated: 'Created',
                            dateModified: 'Last updated',
                            datePublished: 'Published',
                          }"
                          :key="field"
                        >
                          <template v-if="data[field]">
                            <div v-bind="infoLabelAttr">{{ label }}:</div>
                            <div v-bind="infoValueAttr">
                              {{ parseDate(data[field]) }}
                            </div>
                          </template>
                        </template>
                        <div v-bind="infoLabelAttr">Storage:</div>
                        <div v-bind="infoValueAttr">
                          MinIO
                        </div>
                        <div v-bind="infoLabelAttr">Metadata:</div>
                        <div v-bind="infoValueAttr">
                          <a :href="api + '/metadata'" target="_blank" rel="noopener">Canonical JSON-LD</a>
                          <div><a :href="api+'/summary'" target="_blank" rel="noopener">Dataset summary</a></div>
                          <div v-for="link in data.inventoryLinks" :key="link['hs:kind']">
                            <a :href="api+'/inventory/'+link['hs:kind']+'?generation='+data['hs:generation']" target="_blank" rel="noopener">{{link.name}}</a>
                          </div>
                        </div>
                      </v-col>
                    </v-row>
                  </v-card-text>
                </v-card>

                <div
                  v-if="data.contributor?.length"
                  id="contributors"
                  class="mb-6 field"
                >
                  <div v-bind="headingAttr">Contributors</div>
                  <div v-for="(person, i) in data.contributor" :key="i">
                    {{ person.name }}
                    <span v-if="person.affiliation?.name"
                      >· {{ person.affiliation.name }}</span
                    >
                  </div>
                </div>
                <div
                  v-if="data.description"
                  class="mb-6 field"
                  id="description"
                >
                  <div v-bind="headingAttr">Abstract</div>

                  <p
                    class="text-body-1 text-medium-emphasis"
                    style="white-space: pre-line"
                  >
                    {{ data.description }}
                  </p>
                </div>
              </template>
              <div class="mb-6 field" id="content">
                <div v-bind="headingAttr">Content</div>
                <v-alert v-if="data.processing" type="info" variant="tonal">{{
                  data.processing
                }}</v-alert>
                <div id="fileExplorer" class="my-4">
                  <div class="d-flex flex-wrap align-center my-3 ga-3">
                    <v-btn
                      variant="outlined"
                      size="small"
                      prepend-icon="mdi-refresh"
                      :disabled="busy"
                      @click="refresh"
                      >Refresh files</v-btn
                    >
                    <template v-if="remote === false && !editing">
                      <v-btn color="primary" size="small" prepend-icon="mdi-upload" :disabled="busy || listBusy || !tree"
                        @click="uppy?.openDashboard(activeFolder())">Upload files</v-btn>
                      <v-btn size="small" variant="outlined" prepend-icon="mdi-content-copy"
                        :disabled="!explorer?.selectedItems?.length" @click="chooseTransfer('copy')">Copy</v-btn>
                      <v-btn size="small" variant="outlined" :disabled="!explorer?.selectedItems?.length"
                        @click="chooseTransfer('move')">Move or rename</v-btn>
                      <HsUppy ref="uppy" :upload-prefix="root" @file-uploaded="uploaded" />
                      <v-dialog v-model="transferOpen" max-width="540">
                        <v-card :title="operation==='copy'?'Copy files':'Move or rename'">
                          <v-card-text>
                            <v-text-field v-model="destination" :label="selection.length===1?'Destination path':'Destination folder'" />
                            Paths are relative to this resource. Existing files cannot be overwritten.
                          </v-card-text>
                          <v-card-actions><v-spacer/><v-btn @click="transferOpen=false">Cancel</v-btn>
                          <v-btn color="primary" variant="flat" :disabled="!destination.trim()" @click="applyTransfer">Confirm</v-btn></v-card-actions>
                        </v-card>
                      </v-dialog>
                    </template>
                  </div>
                  <v-progress-linear v-if="busy" indeterminate />
                  <v-alert v-if="fileError" type="warning">{{
                    fileError
                  }}</v-alert>
                  <v-dialog v-model="renameOpen" max-width="470">
                    <v-card :title="renameTarget?.children ? 'Rename folder' : 'Rename file'">
                      <form @submit.prevent="saveRename" @keydown.esc.prevent="renameOpen=false">
                        <v-card-text>
                          <v-text-field v-model="newName" autofocus label="New name" variant="outlined"
                            :error-messages="renameError" />
                        </v-card-text>
                        <v-card-actions>
                          <v-spacer />
                          <v-btn title="Cancel rename (Escape)" prepend-icon="mdi-close"
                            type="button" @click="renameOpen=false">Cancel</v-btn>
                          <v-btn title="Save rename (Enter)" prepend-icon="mdi-check" color="primary"
                            variant="flat" type="submit" :disabled="!!renameError">Save</v-btn>
                        </v-card-actions>
                      </form>
                    </v-card>
                  </v-dialog>
                  <div class="text-caption mb-2" role="status" aria-live="polite">
                    {{ explorer?.selectedItems?.length || 0 }} selected · Shift for a range ·
                    Ctrl or ⌘ to toggle · Space to select · Escape to clear
                  </div>
                  <div @click.capture="selectRow" @keydown.capture="selectionKey"
                    @mousedown.capture="guardSelection">
                  <div v-if="paged" class="d-flex flex-wrap ga-2 mb-2">
                    <v-btn v-if="prefix" size="small" @click="browse(prefix.split('/').slice(0,-1).join('/'))">Up</v-btn>
                    <strong>{{prefix || "Content"}}</strong>
                    <v-btn v-for="folder in folders" :key="folder" size="small" prepend-icon="mdi-folder" @click="browse(folder)">{{folder.split('/').pop()}}</v-btn>
                    <v-btn v-if="cursor" :disabled="listBusy" size="small" @click="browse(prefix,true)">Load more</v-btn>
                  </div>
                  <cz-file-explorer
                    v-if="tree"
                    :key="revision"
                    :root-directory="tree"
                    ref="explorer"
                    :is-read-only="remote || editing"
                    :upload="uploadFiles"
                    :max-upload-size-per-file="10485760"
                    :rename-file-or-folder="renameFileOrFolder"
                    :delete-file-or-folder="deleteFileOrFolder"
                    :load-file-preview="loadFilePreview"
                    :has-file-metadata="canDownload"
                    @show-metadata="showMetadata"
                    :has-folders="true"
                    :can-download-item="canDownload"
                    @download="download"
                  />
                  </div>
                  <PilotFileMetadata :editable="data.pilotEditable && !editing" :generation="data['hs:generation']" @merged="refreshPart" @open-file="loadPart" :parts="listed" :api="api" :status="data.creativeWorkStatus.name" />
                </div>
              </div>
              <div
                v-if="!editing && data.funding && data.funding.length"
                class="mb-6 field"
                id="funding"
              >
                <div v-bind="headingAttr">Funding</div>
                <p class="text-body-2 text-medium-emphasis mb-4">
                  This resource was created using funding from the following
                  sources:
                </p>
                <v-expansion-panels
                  multiple
                  elevation="1"
                  :model-value="data.funding.map((_: any, i: number) => i)"
                >
                  <v-expansion-panel
                    v-for="(funding, index) of data.funding"
                    :key="index"
                    :readonly="!(funding.description || funding.funder)"
                  >
                    <v-expansion-panel-title class="bg-grey-lighten-5">
                      <div>
                        <div class="text-body-2">{{ funding.name }}</div>

                        <div
                          v-if="funding.identifier"
                          class="text-body-2 font-weight-light"
                        >
                          Award number: {{ funding.identifier }}
                        </div>
                      </div>

                      <template
                        v-slot:actions
                        v-if="!(funding.description || !!funding.funder)"
                        ><span></span
                      ></template>
                    </v-expansion-panel-title>
                    <v-divider style="flex: none"></v-divider>

                    <v-expansion-panel-text
                      v-if="funding.description || !!funding.funder"
                    >
                      <div
                        class="pt-2 text-body-2 font-weight-light"
                        v-if="funding.description"
                      >
                        {{ funding.description }}
                      </div>
                      <template v-if="!!funding.funder">
                        <div class="d-flex align-center text-body-1 mt-4 mb-2">
                          <v-icon class="mr-2"> mdi-domain </v-icon>
                          <div class="text-body-2 text-medium-emphasis">
                            Funding Organization:
                          </div>
                        </div>
                        <div class="text-body-2">
                          <div>
                            {{ funding.funder.name }}
                          </div>
                          <div>{{ funding.funder.address }}</div>
                          <a
                            v-if="safeWeb(funding.funder.url)"
                            rel="noreferrer"
                            :href="funding.funder.url"
                            >{{ funding.funder.url }}
                          </a>
                        </div>
                      </template>
                    </v-expansion-panel-text>
                  </v-expansion-panel>
                </v-expansion-panels>
              </div>

              <div
                v-if="
                  !editing && (data.relation?.length || data.subjectOf?.length)
                "
                class="mb-6 field"
                id="related"
              >
                <div v-bind="headingAttr">Related Resources</div>
                <v-card variant="outlined" border="grey thin">
                  <v-table class="related-resources-table">
                    <template v-slot:default>
                      <tbody>
                        <tr
                          v-for="(r, i) in [
                            ...(data.relation || []),
                            ...(data.subjectOf || []),
                          ]"
                          :key="'relation-' + i"
                        >
                          <td class="relation-label">
                            {{ r.name || "Related work" }}
                          </td>
                          <td class="relation-url">
                            <div v-if="r.description">{{ r.description }}</div>
                            <a
                              v-if="safeWeb(r.url)"
                              :href="r.url"
                              rel="noreferrer"
                              >{{ r.url }}</a
                            >
                            <span v-else>{{ r.url }}</span>
                            <div
                              v-for="(media, j) in r.associatedMedia || []"
                              :key="j"
                            >
                              {{ media.name }} {{ media.description }}
                              {{ media.contentUrl || media.url }}
                            </div>
                          </td>
                        </tr>
                        <tr
                          v-for="(part, index) in data.hasPart?.filter(
                            (p) => p.url,
                          )"
                          :key="`hp-${index}`"
                        >
                          <td class="relation-label">Has part</td>
                          <td class="relation-url">
                            <a
                              v-if="safeWeb(part.url)"
                              :href="part.url"
                              rel="noreferrer"
                              >{{ part.url }}</a
                            >
                          </td>
                        </tr>

                        <tr
                          v-for="(part, index) in data.isPartOf?.filter(
                            (p) => p.url,
                          )"
                          :key="`ipo-${index}`"
                        >
                          <td class="relation-label">Is part of</td>
                          <td class="relation-url">
                            <a
                              v-if="safeWeb(part.url)"
                              :href="part.url"
                              rel="noreferrer"
                              >{{ part.url }}</a
                            >
                          </td>
                        </tr>
                      </tbody>
                    </template>
                  </v-table>
                </v-card>
              </div>

              <div v-if="!editing" id="additional" class="mb-6 field">
                <div v-bind="headingAttr">Additional Metadata</div>
                <v-table
                  v-if="data.additionalProperty?.length"
                  density="compact"
                >
                  <thead>
                    <tr>
                      <th>Key</th>
                      <th>Value</th>
                      <th>Description</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="(prop, i) in data.additionalProperty" :key="i">
                      <th scope="row">{{ prop.name }}</th>
                      <td>{{ prop.value }}</td>
                      <td>{{ prop.description }}</td>
                    </tr>
                  </tbody>
                </v-table>
                <p v-else>No additional metadata provided.</p>
              </div>
            </v-container>

            <div
              v-if="editing"
              class="sidebar break-word"
              @input.capture="recordInput"
              :inert="busy"
            >
              <div>
                <section
                  v-for="group in sideGroups"
                  :key="group.id"
                  :id="group.id"
                  class="mb-6"
                >
                  <div class="sidebar-heading">{{ group.label }}</div>
                  <cz-form
                    :model-value="project(group.keys)"
                    :schema="group.schema"
                    :uischema="group.layout"
                    :config="formConfig"
                    @update:model-value="updateFields(group.keys, $event)"
                  />
                </section>
              </div>
            </div>
            <div v-else-if="hasSidebar" class="sidebar break-word">
              <div>
                <v-card
                  v-if="data.keywords?.length"
                  id="subject"
                  variant="flat"
                  class="mb-6"
                >
                  <v-card-title class="sidebar-heading pa-0">
                    Subject Keywords
                  </v-card-title>
                  <div>
                    <v-chip
                      v-for="keyword of data.keywords"
                      :key="keyword"
                      size="small"
                      style="margin: 0.15rem"
                      variant="outlined"
                      class="bg-grey-lighten-5"
                      border="thin"
                      >{{ keyword }}</v-chip
                    >
                  </div>
                </v-card>

                <div
                  v-if="hasSpatialFeatures || data.spatialCoverage?.name"
                  id="spatial"
                  class="mb-6"
                >
                  <div class="sidebar-heading">Spatial Coverage</div>
                  <v-card variant="outlined" border="grey thin">
                    <v-card-text flat class="pa-0">
                      <cd-spatial-coverage-map
                        v-if="hasSpatialFeatures"
                        :feature="data.spatialCoverage.geo"
                      />
                    </v-card-text>
                    <div v-if="data.spatialCoverage.srs" class="pa-3">
                      {{ data.spatialCoverage.srs.name }}
                      {{ data.spatialCoverage.srs.code }}
                    </div>
                    <template v-if="data.spatialCoverage.name">
                      <v-divider style="flex: none"></v-divider>
                      <div class="d-flex align-center ga-2 px-4 py-3">
                        <v-icon size="16" color="primary"
                          >mdi-map-marker</v-icon
                        >
                        <div>
                          <div v-bind="infoValueAttr">
                            {{ data.spatialCoverage.name }}
                          </div>
                          <div class="place-name-caption">Place/Area Name</div>
                        </div>
                      </div>
                    </template>
                    <v-divider style="flex: none"></v-divider>
                    <v-expansion-panels accordion flat>
                      <v-expansion-panel>
                        <v-expansion-panel-title color="text-overline">
                          Extent
                        </v-expansion-panel-title>
                        <v-expansion-panel-text>
                          <v-card-text v-if="spatialGeoType == 'GeoShape'">
                            <v-row class="align-start">
                              <v-col cols="12" class="dataset-info pa-0">
                                <div v-bind="infoLabelAttr">
                                  North Latitude:
                                </div>
                                <div v-bind="infoValueAttr" class="text-right">
                                  {{ boxCoordinates.north }}°
                                </div>
                                <div v-bind="infoLabelAttr">
                                  East Longitude:
                                </div>
                                <div v-bind="infoValueAttr" class="text-right">
                                  {{ boxCoordinates.east }}°
                                </div>
                                <div v-bind="infoLabelAttr">
                                  South Latitude:
                                </div>
                                <div v-bind="infoValueAttr" class="text-right">
                                  {{ boxCoordinates.south }}°
                                </div>
                                <div v-bind="infoLabelAttr">
                                  West Longitude:
                                </div>
                                <div v-bind="infoValueAttr" class="text-right">
                                  {{ boxCoordinates.west }}°
                                </div>
                              </v-col>
                            </v-row>
                          </v-card-text>
                          <v-card-text
                            v-if="spatialGeoType == 'GeoCoordinates'"
                          >
                            <v-row class="align-start">
                              <v-col cols="12" class="dataset-info">
                                <div v-bind="infoLabelAttr">Latitude:</div>
                                <div v-bind="infoValueAttr">
                                  {{ data.spatialCoverage.geo.latitude }}°
                                </div>
                              </v-col>
                              <v-col cols="12" class="dataset-info">
                                <div v-bind="infoLabelAttr">Longitude:</div>
                                <div v-bind="infoValueAttr">
                                  {{ data.spatialCoverage.geo.longitude }}°
                                </div>
                              </v-col>
                            </v-row>
                          </v-card-text>
                        </v-expansion-panel-text>
                      </v-expansion-panel>
                      <v-expansion-panel>
                        <v-expansion-panel-title color="text-overline">
                          Coordinate System
                        </v-expansion-panel-title>
                        <v-expansion-panel-text>
                          <v-card-text class="dataset-info one-col pa-0">
                            <div v-bind="infoLabelAttr">
                              Coordinate System/Geographic Projection:
                            </div>
                            <div v-bind="infoValueAttr">WGS 84 EPSG:4326</div>
                            <div v-bind="infoLabelAttr">Coordinate Units:</div>
                            <div v-bind="infoValueAttr">Decimal degrees</div>
                          </v-card-text>
                        </v-expansion-panel-text>
                      </v-expansion-panel>
                    </v-expansion-panels>
                  </v-card>
                </div>

                <div v-if="data.temporalCoverage" id="temporal" class="mb-6">
                  <div class="sidebar-heading">Temporal Coverage</div>
                  <v-card variant="outlined" border="grey thin">
                    <v-card-text>
                      <v-timeline align-top density="compact" line-color="info">
                        <!-- Per the schema, startDate is required and endDate is
                         optional (open-ended periods). Render each item
                         conditionally so an ongoing period doesn't show a
                         dangling End Date row. -->
                        <v-timeline-item
                          v-if="data.temporalCoverage.startDate"
                          dot-color="primary"
                          icon="mdi-calendar"
                          fill-dot
                        >
                          <div>
                            <strong>Start Date</strong>
                            <div>
                              {{ parseDate(data.temporalCoverage.startDate) }}
                            </div>
                          </div>
                        </v-timeline-item>
                        <v-timeline-item
                          v-if="data.temporalCoverage.endDate"
                          dot-color="orange-darken-2"
                          icon="mdi-calendar"
                          fill-dot
                        >
                          <div>
                            <strong>End Date</strong>
                            <div>
                              {{ parseDate(data.temporalCoverage.endDate) }}
                            </div>
                          </div>
                        </v-timeline-item>
                      </v-timeline>
                    </v-card-text>
                  </v-card>
                </div>
                <v-card
                  v-if="data.license"
                  id="license"
                  variant="flat"
                  class="mb-6"
                >
                  <v-card-title class="sidebar-heading pa-0">
                    License
                  </v-card-title>
                  <div class="text-body-2 text-medium-emphasis">
                    <a
                      v-if="safeWeb(data.license.url)"
                      :href="data.license.url"
                      target="_blank"
                      rel="noopener"
                      >{{ data.license.name }}</a
                    >
                    <template v-else>{{ data.license.name }}</template>
                    <p v-if="data.license.description" class="mt-2">
                      {{ data.license.description }}
                    </p>
                  </div>
                </v-card>
              </div>
            </div>
          </div>
        </template>
      </v-container>
    </div>
  </div>
</template>
<script setup lang="ts">
import { ref, onMounted, computed, watch } from "vue";
import { useRoute } from "vue-router";
import { CzForm, CzFileExplorer } from "@cznethub/cznet-vue-core";
import CdAuthorProfile from "./cd.author-profile.vue";
import isEqual from "lodash.isequal";
import SaveButton from "./cd.save-button.vue";
import PilotFileMetadata from "./pilot-file-metadata.vue";

const formConfig = {
  initCollapsed: true,
  showUnfocusedDescription: false,
  vuetify: { commonAttrs: { density: "compact", variant: "outlined" } },
};
const rid = encodeURIComponent(String(useRoute().params.resourceId));
const api = "/api/resources/" + rid;
import HsUppy from "./hs-uppy.vue"
import CdManageAccess from "./cd.manage-access.vue"
const showManageAccess=ref(false),message=ref(""),mode=ref("")
onMounted(async()=>{mode.value=(await get("/api/config")).doiMode})
async function publish(){
 if(!confirm("Enable public reads and freeze content with a "+mode.value+" DOI?"))return
 const r=await fetch("/api/resources/"+rid+"/publish",{method:"POST"})
 if(!r.ok){message.value=(await r.json()).detail;return}
 location.reload()
}

const role=ref("")
const root = api+"/files/";
const authored = api + "/authored";
const data = ref<any>(),
  schema = ref<any>(),
  tree = ref<any>(),
  draft = ref<any>();
const remote = ref<boolean>(),
  editing = ref(false),
  busy = ref(false),
  revision = ref(0);
const explorer=ref<any>(), uppy=ref<any>(),
  error = ref(""),
  fileError = ref("");
let tag: string | null = null;
const order = [
  "name",
  "description",
  "keywords",
  "creator",
  "contributor",
  "license",
  "additionalProperty",
  "funding",
  "relation",
  "subjectOf",
  "spatialCoverage",
  "temporalCoverage",
];
// 6016 personOrOrgDetail, projected onto the current develop definitions.
function detail(label: string, keys: string[]) {
  return {
    type: "VerticalLayout",
    options: { label },
    elements: keys.map((k) => ({
      type: "Control",
      scope: "#/properties/" + k,
    })),
  };
}
const people = {
  elementLabelProp: ["name"],
  childLabelProp: "name",
  showSortButtons: true,
  collapsed: true,
  detail: {
    type: "Control",
    scope: "#",
    options: {
      dropdown: true,
      flat: true,
      title: "Type",
      detail: {
        0: detail("Person", ["name", "email", "affiliation", "identifier"]),
        1: detail("Organization", ["name", "url", "address"]),
      },
    },
  },
};
function controls(keys: string[]) {
  return {
    type: "VerticalLayout",
    elements: keys.map((k) => ({
      type: "Control",
      scope: "#/properties/" + k,
      label: schema.value.properties[k].title || k,
      options: ["creator", "contributor"].includes(k)
        ? people
        : k === "description"
          ? { multi: true }
          : {},
    })),
  };
}
const fields = computed(() => order.filter((k) => schema.value?.properties[k]));
// The published CZNet package provides CzForm, but not the local-only
// CzFormComposed/CzField. Each form owns a disjoint projection of the draft.
function section(id: string, label: string, ...keys: string[]) {
  const properties = Object.fromEntries(
    keys.map((k) => [k, schema.value.properties[k]]),
  );
  return {
    id,
    label,
    keys,
    layout: controls(keys),
    schema: {
      ...schema.value,
      properties,
      required: schema.value.required.filter((k: string) => keys.includes(k)),
    },
  };
}
const mainGroups = computed(() => [
  section("people", "", "name", "creator", "contributor"),
  section("description", "Abstract", "description"),
  section("funding", "Funding", "funding"),
  section("related", "Related Resources", "relation", "subjectOf"),
  section("additional", "Additional Metadata", "additionalProperty"),
]);
const sideGroups = computed(() => [
  section("subject", "Subject Keywords", "keywords"),
  section("spatial", "Spatial Coverage", "spatialCoverage"),
  section("temporal", "Temporal Coverage", "temporalCoverage"),
  section("license", "License", "license"),
]);
function project(keys: string[]) {
  return Object.fromEntries(
    keys.filter((k) => k in draft.value).map((k) => [k, draft.value[k]]),
  );
}
function updateFields(keys: string[], value: Record<string, unknown>) {
  if (!editing.value || !value) return;
  for (const k of keys) {
    if (k in value) draft.value[k] = value[k];
    else delete draft.value[k];
  }
}

async function get(url: string) {
  const r = await fetch(url, { cache: "no-store" });
  if (r.status === 401) throw Error("Sign in required");
  if (!r.ok) throw Error();
  return r.json();
}
const prefix=ref(""), folders=ref<string[]>([]), cursor=ref(""), listBusy=ref(false)
const paged=ref(false), listed=ref<any[]>([])
let serial=0, fileKey=1
function localPath(path:string){return [prefix.value,path].filter(Boolean).join("/")}
async function refreshPart(file:any){
 try{
   data.value=await loadRecord()
   await loadPart(file)
 }catch{fileError.value="Metadata unavailable. Check access and refresh files."}
}
async function loadPart(file:any){
 const gen=data.value["hs:generation"]
 try{
   file.pending="Loading metadata…"
   const path=file.name.split("/").map(encodeURIComponent).join("/")
   const facts=await get(api+"/parts/"+path+(gen?"?generation="+gen:""))
   if(gen!==data.value["hs:generation"] || (facts.etag && facts.etag!==file.etag))throw Error()
   Object.assign(file,facts)
 }catch{file.pending="Processing or unavailable. Refresh files and try again."}
}
async function browse(path:string,append=false){
 const request=++serial
 listBusy.value=true
 try{
   let page=await get(api+"/directory?"+new URLSearchParams({folder:path,cursor:append?cursor.value:"",recursive:String(!paged.value)}))
   if(request!==serial)return
   if(!paged.value && page.cursor){paged.value=true;await browse("");return}
   if(!append){
     prefix.value=path;folders.value=[];fileKey=1
     tree.value={name:"Content",children:[],key:0}
     listed.value=[]
     revision.value++
   }
   for(const row of page.items){
     if(row.folder){folders.value.push(row.name);continue}
     const segments=row.name.split("/")
     const name=segments.pop()
     let parent=tree.value
     if(!paged.value)for(const folder of segments){
       let child=parent.children.find((x:any)=>x.children && x.name===folder)
       if(!child){
         child={name:folder,key:fileKey++,children:[],isUploaded:true}
         parent.children.push(child)
       }
       parent=child
     }
     parent.children.push({key:fileKey++,name,serverName:row.name,etag:row.etag,isUploaded:true,file:null})
     listed.value.push({...row,"@type":"MediaObject"})
   }
   cursor.value=page.cursor||""
   for(const file of listed.value){
     if(!file.sha256 && (document.getElementById("facts-"+file.name) as HTMLDetailsElement)?.open)void loadPart(file)
   }
 }catch{
   tree.value=null;folders.value=[];listed.value=[];cursor.value=""
   fileError.value="Files unavailable. Check access and refresh files."
 }finally{if(request===serial)listBusy.value=false}
}
async function refresh(reload:any=true) {
  fileError.value=""
  try{
    if(reload && !editing.value)data.value=await loadRecord()
    remote.value=!data.value.pilotEditable
    fileCount.value=data.value["hs:fileCount"]
    if(!paged.value)paged.value=fileCount.value>100
    await browse(prefix.value)
  }catch{fileError.value="Files unavailable. Check access and refresh files."}
}
function canDownload(item: any) {
  return !!item.serverName && !item.children;
}
function download(items: any[]) {
  // CzFileExplorer rewrites path for display. Keep the original relative object key.
  for (const item of items.filter(canDownload)) {
    const link = document.createElement("a");
    link.href =
      root +

      item.serverName.split("/").map(encodeURIComponent).join("/");
    link.download = item.name;
    link.click();
  }
}
async function edit() {
  busy.value = true;
  error.value = "";
  try {
    const r = await fetch(authored, { cache: "no-store" });
    if (!r.ok && r.status !== 404) throw Error();
    tag = r.headers.get("etag");
    if (r.ok && !tag) throw Error();
    draft.value = r.ok
      ? await r.json()
      : Object.fromEntries(
          fields.value
            .filter(
              (k) =>
                data.value[k] != null &&
                (!Array.isArray(data.value[k]) || data.value[k].length),
            )
            .map((k) => [k, JSON.parse(JSON.stringify(data.value[k]))]),
        );
    if(typeof draft.value.creator==="string")draft.value.creator=[{"@type":"Person",name:draft.value.creator}]
    editing.value = true;
  } catch {
    error.value = "Unable to load the latest authored metadata.";
  } finally {
    busy.value = false;
  }
}
async function write(
  url: string,
  body: BodyInit,
  condition: string | null,
  ready: (row: any) => boolean,
) {
  busy.value = true;
  error.value = "";
  try {
    const r = await fetch(url, {
      method: "PUT",
      body,
      headers: {
        "Content-Type":url===authored?"application/json":"application/octet-stream",
        ...(condition ? { "If-Match": condition } : { "If-None-Match": "*" }),
      },
    });
    if (!r.ok) {
      error.value =
        r.status === 412
          ? "Existing file or conflicting revision. Reload before retrying."
          : r.status === 400
            ? "Invalid metadata. Check required fields and values."
            : "Write denied or unavailable.";
      return;
    }
    editing.value = false;
    for (let i = 0; i < 20; i++) {
      await new Promise((resolve) => setTimeout(resolve, 350));
      const row = await loadRecord();
      if (ready(row)) {
        data.value = row;
        await refresh();
        return;
      }
    }
    error.value =
      "Accepted. Processing is still pending. Reload to check the result.";
  } catch {
    error.value = "Cannot confirm the result. Reload before retrying.";
  } finally {
    busy.value = false;
  }
}
let lastInput = 0;
function recordInput() {
  lastInput = performance.now();
}
async function save() {
  // CZNet 0.2.42 debounces string and multiline renderers for 300 ms.
  // Freeze the draft while the last pending control updates reach JSON Forms.
  busy.value = true;
  await new Promise((resolve) =>
    setTimeout(resolve, Math.max(0, 400 - (performance.now() - lastInput))),
  );

  const body = JSON.stringify(draft.value);
  const saved = JSON.parse(body);
  return write(authored, body, tag, (row) =>
    Object.keys(saved).every(
      (k) => isEqual(row[k], saved[k]),
    ),
  );
}
const destination=ref(""),operation=ref("copy"),transferOpen=ref(false),selection=ref<any[]>([])
// CZNet 0.4.0 closes its inline input on Enter before some browsers fire
// change. Use its selected rename target and submit once via the original handler.
const renameOpen = ref(false), renameTarget = ref<any>(), newName = ref("")
watch(() => explorer.value?.allItems.find((item:any) => item.isRenaming), item => {
  if (!item) return
  item.isRenaming = false
  renameTarget.value = item
  newName.value = item.name
  renameOpen.value = true
})
const renameError = computed(() => {
  if (!renameOpen.value) return ""
  const name = newName.value.trim()
  if (!name || name.includes("/") || name.includes("\\") || name.startsWith(".")) return "Enter a single name."
  const siblings = explorer.value.getParent(renameTarget.value).children
  return siblings.some((i:any) => i.key !== renameTarget.value.key && i.name === name)
    ? "That name is already in use." : ""
})
async function saveRename(event: SubmitEvent) {
  if (!renameOpen.value || renameError.value) return
  const item = renameTarget.value
  const input = (event.target as HTMLFormElement).querySelector("input")
  renameOpen.value = false
  if (input && item.name !== newName.value.trim()) {
    await explorer.value.onRename(item, {target: input})
  }
}
// The explorer exposes its drag-selection keys through customAttribute.
let anchor: number | undefined
function guardSelection(event: MouseEvent) {
  if ((event.shiftKey || event.ctrlKey || event.metaKey) && (event.target as HTMLElement).closest(".v-treeview-item")) {
    event.preventDefault()
    event.stopPropagation()
  }
}
function selectionKey(event: KeyboardEvent) {
  if ((event.target as HTMLElement).closest("input,button,textarea")) return
  if (event.key === "Escape") {
    explorer.value.unselectAll()
    anchor = undefined
  } else if (event.key === " ") selectRow(event)
}
function selectRow(event: MouseEvent | KeyboardEvent) {
  const target = event.target as HTMLElement
  const row = target.closest<HTMLElement>(".v-treeview-item")
  if (!row || target.closest("input,button,textarea,.v-list-item__prepend")) {
    if (row && target.closest(".v-list-item__prepend")) {
      anchor = undefined
      explorer.value.unselectAll()
    }
    return
  }
  const view = explorer.value
  const key = (el:Element) => Number(el.querySelector("[customattribute]")?.getAttribute("customattribute"))
  const item = view.getItemById(key(row))
  if (!item || item.isDisabled) return
  const toggle = event.ctrlKey || event.metaKey
  const parent = view.getParent(item)
  if (!toggle && !event.shiftKey && event.type === "click") {
    anchor = item.key
    return
  }
  event.preventDefault()
  event.stopPropagation()
  row.focus({preventScroll:true})
  const siblings = new Map<number,any>(parent.children.map((i:any) => [i.key, i]))
  const visible = Array.from(row.closest(".v-treeview")!.querySelectorAll<HTMLElement>(".v-treeview-item"))
    .filter(el => el.getClientRects().length > 0).map(key)
    .filter(id => siblings.has(id) && !siblings.get(id).isDisabled)
  const from = visible.indexOf(anchor ?? -1), to = visible.indexOf(item.key)
  let selected = [item]
  if (event.shiftKey && from >= 0 && to >= 0) {
    selected = visible.slice(Math.min(from,to),Math.max(from,to)+1).map(id => siblings.get(id))
  } else {
    if (toggle) {
      const previous = view.selectedItems.filter((i:any) => visible.includes(i.key))
      selected = previous.some((i:any) => i.key === item.key)
        ? previous.filter((i:any) => i.key !== item.key) : [...previous,item]
    }
    anchor = item.key
  }
  view.unselectAll()
  view.select(selected)
}
function chooseTransfer(kind:string){
  operation.value=kind
  selection.value=[...explorer.value.selectedItems]
  destination.value=selection.value.length===1?selection.value[0].serverName||explorer.value.getPathString(selection.value[0]):""
  transferOpen.value=true
}
function activeFolder(){
  const view=explorer.value
  const item=view.activeDirectoryItem
  return localPath(view.getPathString(item.children?item:view.getParent(item)))
}
const pathUrl=(path:string)=>root+path.split("/").map(encodeURIComponent).join("/")
async function loadFilePreview(item:any){
  const r=await fetch(pathUrl(item.serverName))
  if(!r.ok)throw Error("File unavailable")
  return new Blob([await r.arrayBuffer()],{type:({"txt":"text/plain","csv":"text/csv","jpg":"image/jpeg","jpeg":"image/jpeg","png":"image/png","pdf":"application/pdf"} as Record<string,string>)[item.name.split(".").pop().toLowerCase()]||"application/octet-stream"})
}
function showMetadata(item:any){
  const section=document.getElementById("facts-"+item.serverName) as HTMLDetailsElement
  if(section){section.open=true;section.scrollIntoView({block:"center"})}
}
let resync:number
function waitForFiles(_path:string,_present=true){
 clearTimeout(resync)
 resync=window.setTimeout(()=>refresh(),1100)
}
function uploaded(file:any){waitForFiles(file.meta.dynamic_key)}
async function uploadFiles(items:any[]){
  const results=[]
  for(const item of items){
    if(item.children){results.push(true);continue}
    const path=localPath(explorer.value.getPathString(item))
    try{
      const r=await fetch(pathUrl(path),{method:"PUT",headers:{"Content-Type":"application/octet-stream"},body:item.file})
      if(!r.ok)throw Error()
      item.serverName=path
      item.etag=r.headers.get("etag")
      waitForFiles(path)
      results.push(true)
    }catch{fileError.value="Upload failed. Check the file size, path and existing files.";results.push(false)}
  }
  return results
}
async function mutate(item:any,action:string,target=""):Promise<boolean>{
  if(item.children){
    for(const child of [...item.children]){
      if(!await mutate(child,action,target+"/"+child.name))return false
    }
    return true
  }
  const source=item.serverName
  if(!source)return false
  try{
    const etag=item.etag||(await fetch(pathUrl(source))).headers.get("etag")
    if(!etag)throw Error()
    const r=await fetch(pathUrl(source),{method:action==="delete"?"DELETE":"POST",
      headers:{"Content-Type":"application/json","If-Match":etag},
      body:action==="delete"?undefined:JSON.stringify({action,destination:target})})
    if(!r.ok)throw Error()
    if(action!=="delete")waitForFiles(target)
    if(action!=="copy")waitForFiles(source,false)
    return true
  }catch{fileError.value="File change failed. Check access, source revision and destination. Refresh to see any completed changes.";return false}
}
async function applyTransfer(){
  transferOpen.value=false
  fileError.value=""
  for(const item of selection.value){
    const target=destination.value.trim()+(selection.value.length>1?"/"+item.name:"")
    if(!await mutate(item,operation.value,target)){
      fileError.value="Stopped at "+item.name+". Check for conflicts or changed permissions. Earlier changes may have completed."
      break
    }
  }
}
function deleteFileOrFolder(item:any){return mutate(item,"delete")}
function renameFileOrFolder(item:any,path:string){
 const parent=explorer.value.getPathString(explorer.value.getParent(item))
 const target=path.includes("/")||path===item.name||!parent?path:parent+"/"+path
 return mutate(item,"move",localPath(target))
}
const accessRequired = ref(false)
const signedOut = ref(false)
async function signIn() {
  if ((await (await fetch("/api/session")).json()).oidc) return location.assign("/api/oidc/login?next="+encodeURIComponent(location.pathname))
  if ((await fetch("/api/session?require=true")).ok) location.reload()
}
async function loadRecord(){
  const row=await get(api+"/summary")
  row.inventoryLinks=row.subjectOf.slice(0,2)
  row.subjectOf=row.subjectOf.slice(2)
  row.pilotEditable=["owner","edit"].includes(role.value)&&row.creativeWorkStatus!=="Published"
  row.creativeWorkStatus={name:row.creativeWorkStatus}
  if(typeof row.creator==="string")row.creator=[{name:row.creator}]
  if(!row.spatialCoverage){
    const extent=row["hs:preview"]
    if(extent?.geo?.box){
      const [s,w,n,e]=extent.geo.box.split(" ")
      row.spatialCoverage={...extent,geo:{"@type":"GeoShape",box:[n,e,s,w].join(" ")}}
    }
  }
  return row
}
onMounted(async () => {
  try {
    schema.value = (await get("/api/config")).schema;
    role.value=(await get("/api/resources/"+rid+"/permission")).permission
    if (role.value === "none") {
      signedOut.value = !(await get("/api/session")).signedIn
      accessRequired.value = true
      return
    }
    for(let i=0;i<15;i++){
      try{data.value=await loadRecord();break}catch{await new Promise(r=>setTimeout(r,400))}
    }
    if(!data.value)throw Error();
    await refresh(false);
  } catch {
    error.value =
      "Resource unavailable. Check access or retry after processing.";
  }
});

import PilotToc from "./pilot-toc.vue";
import CdSpatialCoverageMap from "../search-results/cd.spatial-coverage-map.vue";
import { contentTypeLogos } from "@/constants";

const fileCount = ref<number | null>(null);
const tocItems = computed(() => {
  const d = data.value;
  const items = [
    { text: "Overview", to: "#overview" },
    { text: editing.value ? "Resource metadata" : "Details", to: "#details" },
  ];
  if (editing.value)
    return [
      ...items,
      ...[...mainGroups.value.slice(1), ...sideGroups.value].map((g) => ({
        text: g.label,
        to: "#" + g.id,
      })),
      { text: "Content", to: "#content" },
    ];
  if (!editing.value && d.contributor?.length)
    items.push({ text: "Contributors", to: "#contributors" });
  if (!editing.value && d.description)
    items.push({ text: "Abstract", to: "#description" });
  items.push({ text: "Content", to: "#content" });
  if (!editing.value) {
    if (d.funding?.length) items.push({ text: "Funding", to: "#funding" });
    if (d.relation?.length || d.subjectOf?.length)
      items.push({ text: "Related Resources", to: "#related" });
    items.push({ text: "Additional Metadata", to: "#additional" });
    if (d.keywords?.length)
      items.push({ text: "Subject Keywords", to: "#subject" });
    if (hasSpatialFeatures.value || d.spatialCoverage?.name)
      items.push({ text: "Spatial Coverage", to: "#spatial" });
    if (d.temporalCoverage)
      items.push({ text: "Temporal Coverage", to: "#temporal" });
    if (d.license) items.push({ text: "License", to: "#license" });
  }
  return items;
});
function scrollToSection(hash: string) {
  if (hash) document.querySelector(hash)?.scrollIntoView();
}
const spatialGeoType = computed(
  () =>
    data.value?.spatialCoverage?.geo?.["@type"] ||
    data.value?.spatialCoverage?.geo?.type,
);
const hasSpatialFeatures = computed(() =>
  ["GeoCoordinates", "GeoShape"].includes(spatialGeoType.value),
);
const hasSidebar = computed(
  () =>
    data.value.keywords?.length ||
    data.value.spatialCoverage ||
    data.value.temporalCoverage ||
    data.value.license,
);
const boxCoordinates = computed(() => {
  const extents = data.value.spatialCoverage.geo.box
    .trim()
    .split(" ")
    .map((n: string) => +n);
  return {
    north: extents[0],
    east: extents[1],
    south: extents[2],
    west: extents[3],
  };
});
const safeWeb = (value: unknown) =>
  typeof value === "string" && /^https?:\/\//i.test(value);
const infoLabelAttr = {
  class:
    "text-caption text-uppercase text-medium-emphasis font-weight-medium dataset-info__label",
};
const infoValueAttr = {
  class: "text-body-2 dataset-info__value",
};
const headingAttr = {
  class: "section-heading text-subtitle-1 font-weight-bold text-uppercase mb-3",
};
function getStatusColor(status?: string | null): string {
  switch ((status || "").toLowerCase()) {
    case "private":
      return "#d9534f";
    case "discoverable":
      return "#f0ad4e";
    case "public":
      return "#5cb85c";
    case "published":
      return "#4bb5c1";
    default:
      return "grey-darken-1";
  }
}

/**
 * Long-form date for display, e.g. "July 23, 2026".
 *
 * Returns "" for a missing value and echoes the raw string for an
 * unparseable one. The landing page's previous copy did neither, so an
 * absent `dateCreated` rendered the literal text "Invalid Date".
 */
function parseDate(value?: string | null): string {
  if (!value) return "";
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  return parsed.toLocaleString("default", {
    timeZone:"UTC",
    month: "long",
    day: "numeric",
    year: "numeric",
  });
}
</script>
<style lang="scss" scoped>
.details-card {
  border-color: rgba(0, 0, 0, 0.08) !important;
}

.resource-type-icon {
  height: 32px;
  width: 32px;
}

.cc-badge {
  height: 32px;
  width: auto;
  display: block;
}

.section-heading {
  color: rgb(var(--v-theme-accent));
  letter-spacing: 0.05em;
  padding-bottom: 0.4rem;
  margin-bottom: 0.75rem;
  border-bottom: 2px solid rgba(var(--v-border-color), var(--v-border-opacity));
}

// Sidebar section titles — identical treatment to the edit page's, so the
// two views read as modes of each other rather than separate designs.
.sidebar-heading {
  color: rgb(var(--v-theme-accent));
  letter-spacing: 0.05em;
  margin-bottom: 0.5rem;
  font-size: 0.875rem;
  font-weight: 700;
  line-height: 1.375rem;
  text-transform: uppercase;
}

.single-col-layout {
  gap: 1.5rem;

  @media (max-width: 1279px) {
    gap: 0;

    > .page-content,
    > .sidebar,
    > .sidebar > div {
      display: contents;
    }

    #details,
    #contributors {
      order: 1;
    }
    #description {
      order: 2;
    }
    #subject {
      order: 3;
    }
    #spatial {
      order: 4;
    }
    #temporal {
      order: 5;
    }
    #content {
      order: 6;
    }
    #related {
      order: 8;
    }
    #additional {
      order: 9;
    }
    #funding {
      order: 9;
    }
    #citation {
      order: 10;
    }
    #license {
      order: 11;
    }
  }
}

.sidebar {
  flex-basis: 22rem;
  flex-shrink: 0;
  min-width: 0;

  @media (max-width: 1279px) {
    flex-basis: auto;
    width: 100%;
  }
}

.mobile-toc {
  background: rgb(var(--v-theme-surface));

  // The desktop TOC (toc.vue) hides itself below 1100px via its own media
  // query. Show this mobile select only in that same range so the two never
  // overlap.
  @media (min-width: 1100px) {
    display: none !important;
  }
}

.page-content {
  flex-grow: 1;
  max-width: 100%;
  min-width: 0;

  // Below the desktop column threshold the details grid collapses to a
  // single column. Keep a small row-gap so stacked label/value pairs don't
  // run together, but leave column-gap at 0 since there's only one column.
  &.is-sm {
    .dataset-info {
      grid-template-columns: 1fr;
      column-gap: 0;
      row-gap: 0.25rem;
    }

    .dataset-info__label {
      // Tighten the gap between a label and its value when stacked, while
      // still giving room above to separate from the previous pair.
      margin-top: 0.5rem;
    }

    .dataset-info__label:first-child {
      margin-top: 0;
    }
  }
}

:deep(.map-container) {
  height: 15rem;
}

.dataset-info {
  display: grid;
  grid-template-columns: max-content 1fr;
  column-gap: 1.5rem;
  row-gap: 0.5rem;
  justify-content: start;
  align-items: baseline;
  align-content: baseline;

  &.one-col {
    grid-template-columns: 1fr;
    row-gap: 0.25rem;
  }
}

// Visual separator under each label so the eye can pick out the "this is a
// field name" rows from the values without relying on color alone.
.dataset-info__label {
  letter-spacing: 0.05em;
  line-height: 1.4;
}

.place-name-caption {
  font-size: 0.6875rem;
  letter-spacing: 0.05em;
  line-height: 1.2;
  text-transform: uppercase;
  color: rgba(0, 0, 0, 0.5);
}

.dataset-info__value {
  line-height: 1.4;
}

:deep(#fileExplorer .v-sheet) {
  background-color: #f6f6f6 !important;
}

// Related Resources table: long URLs were overflowing and forcing a
// horizontal scrollbar on the table. Wrap long URLs at any character so the
// URL column fits; keep the relation label ("Has part", "Is part of",
// "Subject of") on one line so it stays readable.
.related-resources-table {
  :deep(.relation-label) {
    white-space: nowrap;
    padding-right: 1.5rem !important;
  }

  :deep(.relation-url),
  :deep(.relation-url a) {
    overflow-wrap: anywhere;
    word-break: break-word;
  }
}

.app-shell {
  display: flex;
  align-items: flex-start;
  gap: 1.5rem;
}

// Tighten the TOC ↔ content gap on smaller laptops so the saved space goes to
// the content area, not the gutter.
@media (max-width: 1439px) {
  .app-shell {
    gap: 1rem;
  }
}

.app-content {
  flex: 1 1 auto;
  min-width: 0;
}
.app-content {
  overflow-wrap: anywhere;
}
:deep(.map-container) {
  min-width: 0;
}
</style>
