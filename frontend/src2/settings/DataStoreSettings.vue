<script setup lang="ts">
import NumberInput from '../components/NumberInput.vue'
import { formatNumber } from '../helpers'
import SettingItem from './SettingItem.vue'
import useSettings from './settings'

const settings = useSettings()
settings.load()
</script>

<template>
	<div class="flex w-full flex-col gap-6 overflow-y-scroll p-8 px-10 max-sm:p-4">
		<!-- //// Neoffice — __() wrapping: upstream hardcodes English, our fleet is French -->
		<h1 class="text-2xl-semibold">{{ __("Data Store") }}</h1>

		<!-- //// Neoffice — __() wrapping: upstream hardcodes English, our fleet is French -->
		<SettingItem
			:label="__('Enable')"
			:description="__('Enable the data store to store database tables into a duckdb database for faster & cross-database queries.')"
		>
			<Toggle v-model="settings.doc.enable_data_store" />
		</SettingItem>

		<!-- //// Neoffice — __() wrapping: upstream hardcodes English, our fleet is French -->
		<SettingItem
			:label="__('Row Limit')"
			:description="__('Set the maximum number of rows per table that will be imported into the data store. Default is {0}', formatNumber(1_000_000, 0))"
		>
			<NumberInput v-model="settings.doc.max_records_to_sync" class="w-28" />
		</SettingItem>

		<!-- //// Neoffice — __() wrapping: upstream hardcodes English, our fleet is French -->
		<SettingItem
			:label="__('Memory Limit')"
			:description="__('Set the maximum memory usage while importing tables into the data store. Default is 512MB')"
		>
			<NumberInput v-model="settings.doc.max_memory_usage" class="w-28" />
		</SettingItem>

		<div class="flex justify-end">
			<!-- //// Neoffice — __() wrapping: upstream hardcodes English, our fleet is French -->
			<Button
				:label="__('Update')"
				variant="solid"
				:disabled="!settings.isdirty"
				:loading="settings.saving"
				@click="() => settings.save()"
			/>
		</div>
	</div>
</template>
