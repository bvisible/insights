//// Neoffice — added file (no upstream equivalent).
// Frappe's shared list filter (`@framework/ui/Filter`) writes its words in English in its code, so the « Filter »
// button of the lists of workbooks and dashboards, and the window it opens, were English for every reader
// (neoffice-maintenance#1354). They go through `__` while the app is built. The file itself stays Frappe's: Commera
// reads the same one and replaces the same words when it is built. To remove once upstream translates them.
// The same way, a condition of that window holds on a phone: see PHONE_CONDITION.

// Read when a label is shown: this module is evaluated before the catalogue arrives. Written out in full for the
// extractor of the words to translate.
const OPERATORS = `const operatorWords = () => ({
  'Equals': globalThis.__('Equals', null, 'Filter operator'),
  'Not equals': globalThis.__('Not equals', null, 'Filter operator'),
  'Like': globalThis.__('Like', null, 'Filter operator'),
  'Not like': globalThis.__('Not like', null, 'Filter operator'),
  'In': globalThis.__('In', null, 'Filter operator'),
  'Not in': globalThis.__('Not in', null, 'Filter operator'),
  'Is': globalThis.__('Is', null, 'Filter operator'),
  'Between': globalThis.__('Between', null, 'Filter operator'),
  'Timespan': globalThis.__('Timespan', null, 'Filter operator'),
  'Greater than': globalThis.__('Greater than', null, 'Filter operator'),
  'Less than': globalThis.__('Less than', null, 'Filter operator'),
  'Greater than or equal to': globalThis.__('Greater than or equal to', null, 'Filter operator'),
  'Less than or equal to': globalThis.__('Less than or equal to', null, 'Filter operator'),
});
`

// The fields every doctype can be filtered on; the others say the label of their doctype, in the catalogue already.
const FIELDS = `const fieldWords = () => ({
  'Created By': globalThis.__('Created By', null, 'A filter field'),
  'Last Updated On': globalThis.__('Last Updated On', null, 'A filter field'),
});
`

// The month and the days of a calendar, from the browser, in the language `src2/helpers/timeAgo.ts` reads too.
const CALENDAR = `
const readerLanguage = String(window.user_lang || window.frappe?.boot?.lang || 'en').replace('_', '-')
const monthName = new Intl.DateTimeFormat(readerLanguage, { month: 'short' })
const dayName = new Intl.DateTimeFormat(readerLanguage, { weekday: 'long' })
const months = Array.from({ length: 12 }, (_, month) => monthName.format(new Date(2026, month, 1)))
`

/** @param {string} word a word a component of frappe-ui shows when it is given none */
const unlessGiven = (word) => [`: ${word},`, `: () => globalThis.__(${word}),`]

// Frappe draws a condition on one line of fixed columns (140 px for the field, 180 px for the value): on a phone the
// window went from 10 to 535 px, with the value and the cross out of the screen. Below `sm`, a condition takes two
// lines, the field and its cross, then the operator and the value. From `sm` up its box is `contents`: the columns are
// Frappe's, as they were. To remove once upstream's window holds on a phone.
export const PHONE_CONDITION = [
	[
		'class="min-w-72 p-2 sm:min-w-[400px]"',
		'class="min-w-72 p-2 max-sm:w-[calc(100vw-20px)] max-sm:max-w-[25rem] sm:min-w-[400px]"',
	],
	[
		'class="mb-3 grid grid-cols-[auto_auto_auto_auto_auto] items-center gap-x-2 gap-y-3"',
		'class="mb-3 grid gap-x-2 max-sm:grid-cols-1 max-sm:gap-y-4 sm:grid-cols-[auto_auto_auto_auto_auto] sm:items-center sm:gap-y-3"',
	],
	[
		'<template v-for="(f, i) in model" :key="i">',
		'<div v-for="(f, i) in model" :key="i" class="flex min-w-0 flex-wrap items-center gap-2 sm:contents">',
	],
	[
		'@click="removeFilter(i)"\n\t\t\t\t\t\t/>\n\t\t\t\t\t</template>',
		'@click="removeFilter(i)"\n\t\t\t\t\t\t/>\n\t\t\t\t\t</div>',
	],
	[
		'class="w-13 pl-2 text-end text-base text-ink-gray-5"',
		'class="text-base text-ink-gray-5 max-sm:order-first max-sm:min-w-6 sm:w-13 sm:pl-2 sm:text-end"',
	],
	// The field takes what the word before it and the cross leave, so what follows goes to the second line.
	[
		'<div class="min-w-[140px]">',
		'<div class="max-sm:order-first max-sm:min-w-0 max-sm:grow max-sm:basis-[calc(100%-5rem)] sm:min-w-[140px]">',
	],
	['<div class="w-[180px]">', '<div class="max-sm:min-w-28 max-sm:flex-1 sm:w-[180px]">'],
	['class="flex"', 'class="flex max-sm:order-first"'],
]

/**
 * The end of a file's path -> what is replaced in it, every time it is there.
 * @type {Record<string, string[][]>}
 */
export const SHARED_WORDS = {
	'/components/Filter/Filter.vue': [
		['label="Filter"', `:label="__('Filter')"`],
		['tooltip="Clear All Filters"', `:tooltip="__('Clear All Filters')"`],
		['aria-label="Clear All Filters"', `:aria-label="__('Clear All Filters')"`],
		['label="Clear All Filters"', `:label="__('Clear All Filters')"`],
		['"Where" : "And"', `__('Where', null, 'A filter row') : __('And', null, 'A filter row')`],
		// The search box of the two lists of fields: frappe-ui says « Select option » there by default.
		[':modelValue="null"', `:modelValue="null" :placeholder="__('Select field')"`],
		['placeholder="Select field"', `:placeholder="__('Select field')"`],
		['placeholder="Equals"', `:placeholder="__('Equals', null, 'Filter operator')"`],
		['aria-label="Remove filter"', `:aria-label="__('Remove filter')"`],
		['label="Add Filter"', `:label="__('Add Filter')"`],
		['Empty - Choose a field to filter by', `{{ __('Empty - Choose a field to filter by') }}`],
		...PHONE_CONDITION,
	],
	'/components/Filter/getFilterableFields.ts': [
		['const toFilterField =', `${FIELDS}const toFilterField =`],
		[
			'label: f.label ?? f.fieldname,',
			"label: fieldWords()[f.label ?? ''] ?? globalThis.__(f.label ?? f.fieldname),",
		],
	],
	'/components/Filter/MultiSelectInput.vue': [["'Select options'", "__('Select options')"]],
	'/components/Filter/MultiLinkInput.vue': [
		[
			"`Search ${(field.options ?? '').toLowerCase()}`",
			"__('Search {0}', [__(field.options ?? '').toLowerCase()])",
		],
		['emptyText="No results found"', `:emptyText="__('No results found')"`],
	],
	'/components/Filter/operators.ts': [
		['const STRING_TYPES =', `${OPERATORS}const STRING_TYPES =`],
		[
			'  label,\n  value,\n});',
			'  get label() {\n    return operatorWords()[label] ?? label;\n  },\n  value,\n});',
		],
	],
	'/components/Filter/valueControl.ts': [
		['label: "Set"', "get label() { return globalThis.__('Set', null, 'A filter value') }"],
		[
			'label: "Not Set"',
			"get label() { return globalThis.__('Not Set', null, 'A filter value') }",
		],
		// The spans are Frappe's own words, already in its catalogue.
		['label: titleCase(v)', 'get label() { return globalThis.__(titleCase(v)) }'],
		['return "Set";', "return globalThis.__('Set', null, 'A filter value');"],
		['return "Last Week";', "return globalThis.__('Last Week');"],
		['return "Yes";', "return globalThis.__('Yes');"],
		['return "Select a Value";', "return globalThis.__('Select a Value');"],
		['return "Select an Option";', "return globalThis.__('Select an Option');"],
	],
	// The fields on the bar of a list, beside the « Filter » button: what the « ≈ » and « = » buttons say under the mouse.
	'/components/QuickFilter/QuickFilterInputs.vue': [
		[
			'? "Equals" : "Like"',
			"? globalThis.__('Equals', null, 'Filter operator') : globalThis.__('Like', null, 'Filter operator')",
		],
	],
	// The controls of frappe-ui a value is chosen with: the same words wherever Insights uses them.
	'/components/MultiSelect/MultiSelect.vue': [
		unlessGiven("'Select option'"),
		unlessGiven("'No results'"),
		[
			'`${selectedOptions.value.length} selected`',
			"globalThis.__('{0} selected', [selectedOptions.value.length])",
		],
		['`${maxCount} selected`', "globalThis.__('{0} selected', [maxCount])"],
		['                  Clear All\n', "                  {{ __('Clear All') }}\n"],
		['                  Select All\n', "                  {{ __('Select All') }}\n"],
	],
	'/components/Combobox/Combobox.vue': [
		unlessGiven("'Select option'"),
		unlessGiven("'No results'"),
	],
	'/components/Select/Select.vue': [unlessGiven("'Select option'"), unlessGiven("'No options'")],
	'/components/DatePicker/DatePicker.vue': [
		unlessGiven("'Select date'"),
		['today-label="Today"', `:today-label="__('Today')"`],
	],
	'/components/DatePicker/DateRangePicker.vue': [
		unlessGiven("'Select range'"),
		['today-label="Today"', `:today-label="__('Today')"`],
	],
	'/components/DatePicker/DateTimePicker.vue': [
		unlessGiven("'Select date & time'"),
		['today-label="Now"', `:today-label="__('Now')"`],
		['placeholder="Select time"', `:placeholder="__('Select time')"`],
	],
	'/components/DatePicker/CalendarPanel.vue': [
		["import { months } from './utils'", CALENDAR],
		['WEEKDAYS[date.day()]', 'dayName.format(date.toDate())'],
	],
}

const PACKAGE = /\/(?:frappe-ui|(?:frappe|@framework)\/ui)\//

/**
 * @param {string} code
 * @param {string[][]} rules
 * @param {(word: string) => void} [missed] told each word the file no longer has
 */
export function translateWords(code, rules, missed = () => {}) {
	return rules.reduce((text, [from, to]) => {
		if (!text.includes(from)) missed(from)
		return text.replaceAll(from, () => to)
	}, code)
}

export default function sharedWords() {
	return {
		name: 'neoffice-shared-words',
		enforce: 'pre',
		/**
		 * @param {string} code
		 * @param {string} id
		 */
		transform(code, id) {
			const path = id.replaceAll('\\', '/')
			const end =
				PACKAGE.test(path) && Object.keys(SHARED_WORDS).find((e) => path.endsWith(e))
			if (!end) return null
			const missed = (/** @type {string} */ from) =>
				this.warn(`${end}: « ${from} » is no longer there`)
			return { code: translateWords(code, SHARED_WORDS[end], missed), map: null }
		},
	}
}
