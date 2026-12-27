//// Neoffice — added file (no upstream equivalent): the state of a data source stayed in English in the list of the
//// sources, whatever the language of the reader (neoffice-maintenance#1354).
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { createSSRApp, h } from 'vue'
import { renderToString } from 'vue/server-renderer'
import { installTranslate } from '../translation'

const SOURCES = [
	{ name: 'a', title: 'Shop', status: 'Active', database_type: 'MariaDB' },
	{ name: 'b', title: 'Archive', status: 'Inactive', database_type: 'MariaDB' },
]

vi.mock('../session', () => ({ default: { user: { is_admin: false } } }))
vi.mock('../users/users', () => ({ default: () => ({ getUser: () => undefined }) }))
vi.mock('../composables/useIsMobile', async () => {
	const { ref } = await import('vue')
	return { useIsMobile: () => ref(false) }
})
vi.mock('./data_source', () => ({
	default: () => ({ sources: SOURCES, getSources: () => {} }),
	getDatabaseLogo: () => null,
}))
// what the list of frappe-ui writes in a cell: the label of its column, the stored value without one
vi.mock('frappe-ui/experimental', () => ({
	ListView: {
		props: ['columns', 'rows'],
		setup: (props: any) => () =>
			props.rows.map((row: any) =>
				h('p', [
					row.title,
					props.columns.map((column: any) =>
						h('i', column.getLabel ? column.getLabel({ row }) : row[column.key]),
					),
				]),
			),
	},
}))

beforeEach(() => {
	vi.stubGlobal('window', { translatedMessages: { Active: 'Actif', Inactive: 'Inactif' } })
	vi.stubGlobal('document', { title: '' })
})
afterEach(() => void vi.unstubAllGlobals())

it('says the state of a source in the language of the reader', async () => {
	const { default: DataSourceList } = await import('./DataSourceList.vue')
	const app = createSSRApp({ render: () => h(DataSourceList as any) })
	installTranslate(app)
	app.config.warnHandler = () => {}
	app.component('Dialog', { render: () => null }) // the windows of a new source, closed
	const html = await renderToString(app)
	expect(html).toContain('<i>Actif</i>')
	expect(html).toContain('<i>Inactif</i>')
	expect(html).not.toContain('<i>Active</i>')
})
