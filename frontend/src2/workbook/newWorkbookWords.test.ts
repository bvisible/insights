//// Neoffice — added file (no upstream equivalent): the page of a new workbook, the first one a person sees, was in
//// English only (neoffice-maintenance#1354).
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

const read = (name: string) => readFileSync(join(__dirname, name), 'utf8')
const translated = (source: string, words: string) => source.includes(`__('${words}')`)

describe('the page of a new workbook', () => {
	it.each([
		['WorkbookQueryEmptyState.vue', 'Select an interface to start'],
		['WorkbookQueryEmptyState.vue', 'Query Builder'],
		['WorkbookQueryEmptyState.vue', 'Create queries with a visual interface'],
		['WorkbookQueryEmptyState.vue', 'Create queries with raw SQL'],
		['WorkbookQueryEmptyState.vue', 'Create queries with a python script'],
		['WorkbookSidebar.vue', 'No queries'],
		['WorkbookSidebar.vue', 'No charts'],
		['WorkbookSidebar.vue', 'No dashboards'],
		['WorkbookNavbar.vue', 'Untitled Workbook'],
		['Workbook.vue', 'You have not added any queries yet'],
		['../query/components/QueryBuilderSourceSelector.vue', 'No Table Selected'],
		['../query/components/QueryOperations.vue', 'Operations'],
	])('%s takes « %s » from the catalogue', (file, words) => {
		expect(translated(read(file), words)).toBe(true)
	})
})
