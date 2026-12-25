// //// Neoffice — added file (no upstream equivalent): « Summarize » (its window and its line among the operations) and
// //// « Search by Title » stayed in English whatever the language of the reader (neoffice-maintenance#1354).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createSSRApp, defineComponent, h, reactive } from 'vue'
import { renderToString } from 'vue/server-renderer'
import DataSourceTableList from './data_source/DataSourceTableList.vue'
import QueryOperations from './query/components/QueryOperations.vue'
import SummarySelectorDialog from './query/components/SummarySelectorDialog.vue'
import { installTranslate } from './translation'

vi.mock('./data_source/data_source', async (original) => ({
	...(await original<object>()),
	default: () => ({ getSource: () => ({ title: 'Shop' }) }),
}))
vi.mock('./data_source/tables', () => ({
	default: () => ({ getTables: () => Promise.resolve([]), updatingDataSourceTables: false }),
}))
// The two pickers of a line have their own words and need a browser to open.
vi.mock('./charts/components/DimensionPicker.vue', () => ({ default: { render: () => null } }))
vi.mock('./charts/components/MeasurePicker.vue', () => ({ default: { render: () => null } }))

// Each word the catalogue knows comes back between brackets: one left bare did not go through it.
const words = [
	'Summarize',
	'by',
	'Group By',
	'Aggregate',
	'Add',
	'Clear',
	'Done',
	'Search by Title',
]
const said = (props: string[]) =>
	defineComponent({
		inheritAttrs: false,
		setup:
			(_, { attrs, slots }) =>
			() =>
				h('div', [...props.map((name) => attrs[name] as string), slots.default?.()]),
	})

async function text(component: any, props: object, query?: object) {
	const app = createSSRApp({ render: () => h(component, props) })
	installTranslate(app)
	app.config.warnHandler = () => {}
	app.component('Dialog', said([]))
	app.component('Button', said(['label']))
	app.component('FormControl', said(['placeholder']))
	if (query) app.provide('query', query)
	const html = await renderToString(app)
	return html
		.replace(/<!--.*?-->/gs, '')
		.replace(/<[^>]+>/g, ' ')
		.replace(/\s+/g, ' ')
}

describe('the words the catalogue has are the ones the reader sees', () => {
	beforeEach(() => {
		const translatedMessages = Object.fromEntries(words.map((word) => [word, `[${word}]`]))
		vi.stubGlobal('window', { translatedMessages })
		vi.stubGlobal('document', { title: '' })
	})
	afterEach(() => vi.unstubAllGlobals())

	it('in the window that summarizes', async () => {
		const query = { getColumnsForSelection: () => Promise.resolve([]) }
		const shown = await text(SummarySelectorDialog, { modelValue: true }, query)
		for (const word of ['Summarize', 'Group By', 'Aggregate', 'Clear', 'Done'])
			expect(shown).toContain(`[${word}]`)
		expect(shown.match(/\+ \[Add\]/g)).toHaveLength(2)
	})

	it('on the line of the operation', async () => {
		const operation = {
			type: 'summarize',
			measures: [{ measure_name: 'sum_of_total' }],
			dimensions: [{ column_name: 'customer' }],
		}
		const query = reactive({ doc: { operations: [operation] }, activeOperationIdx: -1 })
		const shown = await text(QueryOperations, {}, query)
		expect(shown).toContain('[Summarize] sum_of_total [by] customer')
	})

	it('in the search of the tables of a data source', async () => {
		expect(await text(DataSourceTableList, { name: 'shop' })).toContain('[Search by Title]')
	})
})
