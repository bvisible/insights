//// Neoffice — added file (no upstream equivalent).
// Frappe's shared list filter (`@framework/ui/Filter`) writes its words in English in its code, so the « Filter »
// button of the lists of workbooks and dashboards, and the window it opens, were English for every reader
// (neoffice-maintenance#1354). They go through `__` while the app is built. The file itself stays Frappe's: Commera
// reads the same one and replaces the same words when it is built. To remove once upstream translates them.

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
	],
	'/components/Filter/getFilterableFields.ts': [
		['const toFilterField =', `${FIELDS}const toFilterField =`],
		[
			'label: f.label ?? f.fieldname,',
			"label: fieldWords()[f.label ?? ''] ?? globalThis.__(f.label ?? f.fieldname),",
		],
	],
	'/components/Filter/MultiSelectInput.vue': [["'Select options'", "__('Select options')"]],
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
	],
}

const PACKAGE = /\/(?:frappe|@framework)\/ui\//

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
