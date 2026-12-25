<script setup lang="ts">
import { computed, inject, ref, watchEffect } from 'vue'
import DimensionPicker from '../../charts/components/DimensionPicker.vue'
import MeasurePicker from '../../charts/components/MeasurePicker.vue'
import { copy } from '../../helpers'
import {
	ColumnOption,
	Dimension,
	DimensionOption,
	Measure,
	SummarizeArgs,
} from '../../types/query.types'
import { makeDimension } from '../helpers'
import { Query } from '../query'

const props = defineProps<{
	summary?: SummarizeArgs
}>()
const emit = defineEmits({ select: (args: SummarizeArgs) => true })
const showDialog = defineModel()

const query = inject<Query>('query')!
const columnOptions = ref<ColumnOption[]>([])
query.getColumnsForSelection().then((cols) => (columnOptions.value = cols))

const dimensionOptions = computed<DimensionOption[]>(() => {
	return columnOptions.value
		.map((o) => ({ name: o.value, type: o.data_type }))
		.map(makeDimension)
		.map((o) => ({
			...o,
			label: o.dimension_name,
			value: o.column_name,
		}))
})

const measures = ref<Measure[]>([])
const dimensions = ref<Dimension[]>([])

if (props.summary?.measures) {
	measures.value = copy(props.summary.measures as Measure[])
}
if (props.summary?.dimensions) {
	dimensions.value = copy(props.summary.dimensions)
}

watchEffect(() => {
	if (!measures.value.length) {
		addMeasure()
	}
	if (!dimensions.value.length) {
		addDimension()
	}
})

function isValidMeasure(m: Measure) {
	return ('column_name' in m && m.column_name) || ('expression' in m && m.expression.expression)
}
const areAllMeasuresValid = computed(() => measures.value.every((m) => isValidMeasure(m)))
const areAllDimensionsValid = computed(() => dimensions.value.every((d) => d.column_name))

function addMeasure() {
	measures.value.push({
		measure_name: '',
		column_name: '',
		aggregation: '',
		data_type: 'Decimal',
	})
}
function addDimension() {
	dimensions.value.push({
		column_name: '',
		data_type: 'String',
		granularity: undefined,
		dimension_name: '',
	})
}
function resetSelections() {
	measures.value = []
	dimensions.value = []
}
function confirmSelections() {
	emit('select', {
		measures: measures.value.filter((m) => isValidMeasure(m)),
		dimensions: dimensions.value.filter((d) => d.column_name),
	})
	showDialog.value = false
}
</script>

<template>
	<Dialog :open="showDialog" size="2xl" bare>
		<template #default>
			<div class="min-w-[36rem] rounded-6 bg-surface-base px-4 pb-6 pt-5 text-base sm:px-6">
				<div class="flex items-center justify-between pb-4">
					<!-- //// Neoffice — the words of this window go through __() so the catalogue can say them (neoffice-maintenance#1354) -->
					<h3 class="text-3xl-semibold leading-6 text-ink-gray-8">
						{{ __('Summarize') }}
					</h3>
					<Button variant="ghost" @click="showDialog = false" icon="lucide-x" size="md">
					</Button>
				</div>
				<div class="flex flex-col gap-4">
					<div class="flex gap-4">
						<div class="flex-1 flex-shrink-0">
							<!-- //// Neoffice — __() added, as above -->
							<p class="mb-1.5 text-p-sm text-ink-gray-5">{{ __('Group By') }}</p>
							<div class="flex flex-col gap-2">
								<DimensionPicker
									v-for="(dimension, idx) in dimensions"
									:key="idx"
									v-model="dimensions[idx]"
									:options="dimensionOptions"
									@remove="dimensions.splice(idx, 1)"
								/>
							</div>
							<button
								class="mt-1.5 text-left text-xs text-ink-gray-5 hover:underline"
								@click="addDimension"
							>
								<!-- //// Neoffice — __() added, as above -->
								+ {{ __('Add') }}
							</button>
						</div>
						<div class="flex-1 flex-shrink-0">
							<!-- //// Neoffice — __() added, as above -->
							<p class="mb-1.5 text-p-sm text-ink-gray-5">{{ __('Aggregate') }}</p>
							<div class="flex flex-col gap-2">
								<MeasurePicker
									v-for="(measure, idx) in measures"
									:key="idx"
									v-model="measures[idx]"
									:columnOptions="columnOptions"
									@remove="measures.splice(idx, 1)"
								/>
							</div>
							<button
								class="mt-1.5 text-left text-xs text-ink-gray-5 hover:underline"
								@click="addMeasure"
							>
								<!-- //// Neoffice — __() added, as above -->
								+ {{ __('Add') }}
							</button>
						</div>
					</div>
					<div class="mt-2 flex justify-end">
						<div class="flex gap-2">
							<!-- //// Neoffice — __() added, as above, on both buttons -->
							<Button
								:label="__('Clear')"
								variant="outline"
								@click="resetSelections"
							/>
							<Button
								:label="__('Done')"
								variant="solid"
								:disabled="!areAllMeasuresValid && !areAllDimensionsValid"
								@click="confirmSelections"
							/>
						</div>
					</div>
				</div>
			</div>
		</template>
	</Dialog>
</template>
