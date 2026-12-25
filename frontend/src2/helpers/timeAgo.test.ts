//// Neoffice — added file (no upstream equivalent): « 2 weeks ago » is said in the reader's language
//// (neoffice-maintenance#1354).
import { readFileSync, readdirSync } from 'node:fs'
import { join } from 'node:path'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { timeAgo, useTimeAgo } from './timeAgo'

const MINUTE = 60_000
const DAY = 24 * 60 * MINUTE

function read(language: string | undefined) {
	vi.stubGlobal('window', { user_lang: language })
}

afterEach(() => vi.unstubAllGlobals())

describe('how long ago, in the reader\'s language', () => {
	it.each([
		[5 * MINUTE, 'il y a 5 minutes'],
		[DAY, 'hier'],
		[3 * DAY, 'il y a 3 jours'],
		[14 * DAY, 'il y a 2 semaines'],
		[31 * DAY, 'le mois dernier'],
		[2 * 365 * DAY, 'il y a 2 ans'],
	])('says %i ms ago in French', (ago, words) => {
		read('fr')
		expect(timeAgo(Date.now() - ago)).toBe(words)
		expect(useTimeAgo(Date.now() - ago).value).toBe(words)
	})

	it('says a date to come, and this very minute', () => {
		read('fr')
		expect(timeAgo(Date.now() + 3 * DAY + MINUTE)).toBe('dans 3 jours')
		expect(timeAgo(Date.now())).toBe('maintenant')
	})

	it('reads a language written the way Frappe writes it', () => {
		read('pt_BR')
		expect(timeAgo(Date.now() - 3 * DAY)).toBe('há 3 dias')
	})

	it.each(['en', 'en-GB', undefined, 'not a language'])('keeps the English words for %s', (language) => {
		read(language)
		expect(timeAgo(Date.now() - 14 * DAY)).toBe('2 weeks ago')
	})

	it('is told the language by the page', () => {
		const page = readFileSync(join(__dirname, '../../../insights/www/_insights.py'), 'utf8')
		expect(page).toContain('"user_lang": frappe.local.lang or "en"')
	})

	it('is the only place that takes the English words of VueUse', () => {
		const root = join(__dirname, '..')
		const straight = readdirSync(root, { recursive: true, encoding: 'utf8' })
			.filter((name) => /\.(ts|vue|tsx)$/.test(name) && !/helpers[\\/]timeAgo(\.test)?\.ts$/.test(name))
			.filter((name) => {
				const code = readFileSync(join(root, name), 'utf8')
				return (
					/import \{[^}]*\b(useTimeAgo|formatTimeAgo)\b[^}]*\} from '@vueuse\/core'/.test(code) ||
					code.includes('.fromNow(')
				)
			})
		expect(straight).toEqual([])
	})
})
