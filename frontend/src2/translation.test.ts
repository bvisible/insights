//// Neoffice — added file (no upstream equivalent): « Refresh » stayed in English on a shared dashboard and on the
//// picture of every dashboard, and so did the « Filter » button of the lists (neoffice-maintenance#1354).
import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { computed, createApp } from 'vue'
import sharedWords, { PHONE_CONDITION, SHARED_WORDS, translateWords } from '../sharedWords.js'

const requests: { transform: (data: Record<string, string>) => void }[] = []
vi.mock('frappe-ui', () => ({ createResource: (options: any) => requests.push(options) }))

const FRENCH = {
	Refresh: 'Actualiser',
	Like: "J'aime",
	'Like:Filter operator': 'Contient',
	'{0} of {1}': '{0} sur {1}',
}

async function load() {
	vi.resetModules()
	requests.length = 0
	const module = await import('./translation')
	module.translationPlugin(createApp({}) as any)
	return { ...module, arrive: (words = {}) => requests[0].transform({ ...FRENCH, ...words }) }
}

beforeEach(() => void vi.stubGlobal('window', {}))
afterEach(() => void vi.unstubAllGlobals())

describe('the catalogue', () => {
	it('is read again by what was drawn before it arrived', async () => {
		const { __, arrive } = await load()
		const actions = computed(() => [{ label: __('Refresh') }])
		expect(actions.value[0].label).toBe('Refresh')
		arrive()
		expect(actions.value[0].label).toBe('Actualiser')
	})

	it('has the words of Insights before anything is drawn, and still brings the others', async () => {
		vi.stubGlobal('window', { translatedMessages: { Title: 'Titre' } })
		const { __, arrive } = await load()
		const titleField = { label: __('Title') }
		expect(titleField.label).toBe('Titre')
		expect(__('Like')).toBe('Like')
		// the copy the browser kept of an earlier visit, in another language
		arrive({ Title: 'Titel' })
		expect(__('Like')).toBe("J'aime")
		expect(__('Title')).toBe('Titre')
	})

	it('is read again through a table already built', async () => {
		const { __, arrive, translatedTable } = await load()
		const table = translatedTable(() => ({ refresh: __('Refresh') }))
		table()
		const label = computed(() => table().refresh)
		expect(label.value).toBe('Refresh')
		arrive()
		expect(label.value).toBe('Actualiser')
	})

	it('answers to the form of Insights and to the one of Frappe', async () => {
		const { __, arrive } = await load()
		arrive()
		expect(__('{0} of {1}', '2', '5')).toBe('2 sur 5')
		expect(__('{0} of {1}', [2, 5])).toBe('2 sur 5')
		expect(__('Like')).toBe("J'aime")
		expect(__('Like', null, 'Filter operator')).toBe('Contient')
		expect(__('Refresh', null, 'Filter operator')).toBe('Actualiser')
		expect(__('Unknown', null, 'Filter operator')).toBe('Unknown')
	})
})

describe("Frappe's shared list filter", () => {
	const ui = join(__dirname, '../node_modules/@framework/ui/src')
	const controls = join(__dirname, '../node_modules/frappe-ui/src')

	it.each(Object.entries(SHARED_WORDS))(
		'still writes every word replaced in %s',
		(end, rules) => {
			if (!existsSync(ui)) return
			const missed: string[] = []
			const file = [ui, controls].map((root) => join(root, end)).find(existsSync)!
			translateWords(readFileSync(file, 'utf8'), rules, (from) => missed.push(from))
			expect(missed).toEqual([])
		},
	)

	it('has no fixed word left in its template', () => {
		if (!existsSync(ui)) return
		const id = join(ui, 'components/Filter/Filter.vue')
		const { code } = sharedWords().transform.call(
			{ warn: () => {} },
			readFileSync(id, 'utf8'),
			id,
		)!
		const template = code.slice(0, code.lastIndexOf('</template>'))
		expect(
			template.match(/(?<![:\w-])(?:label|aria-label|tooltip|placeholder)="[^"]+"/g),
		).toBeNull()
	})

	it('holds a condition on a phone, and keeps the columns of Frappe on a computer', () => {
		if (!existsSync(ui)) return
		const file = readFileSync(join(ui, 'components/Filter/Filter.vue'), 'utf8')
		const built = translateWords(file, SHARED_WORDS['/components/Filter/Filter.vue'])
		const everywhere = /(?<=[\s"])(?:min-)?w-\[\d+px\]|(?<=[\s"])grid-cols-\[/g
		expect(file.match(everywhere)).toHaveLength(3)
		expect(built.match(everywhere)).toBeNull()

		const onAComputer = (tag: string) =>
			(tag.match(/class="([^"]*)"/)?.[1] ?? '')
				.split(' ')
				.filter((name) => !name.startsWith('max-sm:'))
				.map((name) => name.replace(/^sm:/, ''))
				.sort()
		const restyled = PHONE_CONDITION.filter(([from]) => from.includes('class="'))
		expect(restyled).toHaveLength(6)
		for (const [from, to] of restyled) expect(onAComputer(to)).toEqual(onAComputer(from))
	})

	it('keeps the value of an operator and says its label in the language of the reader', () => {
		const source =
			'const STRING_TYPES = [];\nconst op = (value, label) => ({\n  label,\n  value,\n});\nreturn op("like", "Like");'
		vi.stubGlobal('__', (word: string, _: null, context: string) => `${word}/${context}`)
		const built = translateWords(source, SHARED_WORDS['/components/Filter/operators.ts'])
		const operator = new Function(built)()
		expect(operator.value).toBe('like')
		expect(operator.label).toBe('Like/Filter operator')
	})

	it('names the operator of a quick filter in the language of the reader', () => {
		const source = 'return (op) => (op === "equals" ? "Equals" : "Like");'
		vi.stubGlobal('__', (word: string, _: null, context: string) => `${word}/${context}`)
		const rules = SHARED_WORDS['/components/QuickFilter/QuickFilterInputs.vue']
		const operatorLabel = new Function(translateWords(source, rules))()
		expect(operatorLabel('equals')).toBe('Equals/Filter operator')
		expect(operatorLabel('like')).toBe('Like/Filter operator')
	})

	it('names the fields it adds itself in the language of the reader', () => {
		const source =
			'const toFilterField = (f) => ({\n  label: f.label ?? f.fieldname,\n});\nreturn toFilterField;'
		vi.stubGlobal('__', (word: string, _?: null, context?: string) => `${word}/${context}`)
		const built = translateWords(
			source,
			SHARED_WORDS['/components/Filter/getFilterableFields.ts'],
		)
		const toFilterField = new Function(built)()
		expect(toFilterField({ label: 'Created By' }).label).toBe('Created By/A filter field')
		expect(toFilterField({ label: 'Status' }).label).toBe('Status/undefined')
		expect(toFilterField({ fieldname: 'status' }).label).toBe('status/undefined')
	})

	it('names the months and the days of a calendar in the language of the reader', () => {
		const [[, words], [, day]] = SHARED_WORDS['/components/DatePicker/CalendarPanel.vue']
		const read = (language: string) => {
			vi.stubGlobal('window', { user_lang: language })
			const date = { toDate: () => new Date(2026, 11, 26) }
			return new Function('date', `${words}; return [months[11], ${day}]`)(date)
		}
		expect(read('fr')).toEqual(['déc.', 'samedi'])
		expect(read('en')).toEqual(['Dec', 'Saturday'])
	})

	it('leaves the other files as they are', () => {
		const plugin = sharedWords()
		expect(
			plugin.transform.call({ warn: () => {} }, 'x', '/a/src2/components/Filter/Filter.vue'),
		).toBeNull()
		expect(plugin.transform.call({ warn: () => {} }, 'x', '/frappe/ui/src/index.ts')).toBeNull()
	})
})
