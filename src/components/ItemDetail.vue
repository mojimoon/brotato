<template>
  <div>
    <DetailHeader :item="selectedItem" :title="itemName(selectedItem)" :color="itemColor" :bg="itemBg">
      <template #badges>
        <div class="badge-row">
          <span v-if="selectedItem.set && selectedItem.set !== 'base'" class="dlc-badge badge-lg" :class="'badge-set-' + selectedItem.set">{{ itemSetName(selectedItem.set) }}</span>
          <span v-if="isUniqueItem(selectedItem)" class="limit-badge unique">{{ S.unique }}</span>
          <span v-else-if="isLimitedItem(selectedItem)" class="limit-badge limited">{{ S.limited }}({{
            selectedItem.max_nb }})</span>
          <el-tooltip v-for="t in evolutionTags(selectedItem)" :key="t.key" :content="t.desc" placement="top"
            effect="dark" :hide-after="0" :disabled="!t.desc">
            <span class="dlc-badge badge-lg" :class="t.cls"><img :src="t.icon" class="badge-icon" />{{ t.label }}</span>
          </el-tooltip>
          <el-tooltip v-if="mutTag" :content="mutTag.desc" placement="top" effect="dark" :hide-after="0">
            <span class="limit-badge mut-limit-badge" :class="mutTag.cls"><img v-if="mutIcon" :src="mutIcon" class="badge-icon" />{{ mutTag.label }}</span>
          </el-tooltip>
        </div>
        <div v-if="tags.length" class="badge-row badge-row-tags">
          <TagBadge v-for="tag in tags" :key="tag" :tag="tag" />
        </div>
      </template>
    </DetailHeader>

    <CurseSection />
    <MutationSection />
    <PriceSection />
    <EffectsList />
    <RelatedSection :entry="selectedItem" />
    <HistorySection :entry-id="selectedItem.id" />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import DetailHeader from './DetailHeader.vue'
import TagBadge from './TagBadge.vue'
import CurseSection from './CurseSection.vue'
import MutationSection from './MutationSection.vue'
import PriceSection from './PriceSection.vue'
import EffectsList from './EffectsList.vue'
import RelatedSection from './RelatedSection.vue'
import HistorySection from './HistorySection.vue'
import {
  selectedItem, S, itemName, isUniqueItem, isLimitedItem, sortedItemTags,
  tierColor, tierBgColor, itemSetName, evolutionTags, mutLimitTag, getIconSrc, rawData,
} from '../store/codexStore'

const itemColor = computed(() => tierColor(selectedItem.value?.tier ?? 0))
const mutTag = computed(() => mutLimitTag(selectedItem.value))
const mutIcon = computed(() => getIconSrc(rawData.value.meta?.evolution_icons?.mutant))
const tags = computed(() => sortedItemTags(selectedItem.value))
const itemBg = computed(() => tierBgColor(selectedItem.value?.tier ?? 0))
</script>
