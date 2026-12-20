'use strict';

// Server-only book configuration.
//
// The live catalogue is provided through the BOOKS_JSON environment variable in
// Vercel. Each entry contains a public id/title plus the full Google Drive download
// URL. Drive URLs stay server-side and are released only after a valid browser
// session is checked by /api/download/authorize.
//
// Example:
//   [{ "id": "public-slug", "title": "Display Title",
//      "url": "https://drive.google.com/uc?export=download&id=DRIVE_FILE_ID" }]
//
// The placeholder BOOKS array below is only a local fallback for development.
// It has no URLs, so every entry is hidden until BOOKS_JSON is configured.
//
// Book IDs are public identifiers only. Drive URLs never appear in frontend HTML/JS
// or in /api/books; they are released only by /api/download/authorize after validation.

const DRIVE_HOSTS = new Set([
    'drive.google.com',
    'drive.usercontent.google.com'
]);

const BOOKS = [
    { id: 'dark-psychology-jonathan-mind', title: 'Dark Psychology — Jonathan Mind', url: '' },
    { id: 'read-people-like-a-book', title: 'Read People Like a Book — Patrick King', url: '' },
    { id: 'laws-of-human-nature', title: 'The Laws of Human Nature — Robert Greene', url: '' },
    { id: 'dark-psychology-and-manipulation', title: 'Dark Psychology and Manipulation — Various Authors', url: '' },
    { id: 'dark-psychology-mind-games', title: 'Dark Psychology Manipulation and Mind Games — Various Authors', url: '' },
    { id: '48-laws-of-power', title: 'The 48 Laws of Power — Robert Greene', url: '' },
    { id: 'art-of-seduction', title: 'The Art of Seduction — Robert Greene', url: '' },
    { id: 'the-crowd', title: 'The Crowd: A Study of the Popular Mind — Gustave Le Bon', url: '' },
    { id: 'rape-of-the-mind', title: 'The Rape of the Mind — Joost A. M. Meerloo', url: '' },
    { id: 'dark-triad', title: 'The Dark Triad of Personality — Minna Lyons', url: '' },
    { id: 'get-anyone', title: 'Get Anyone to Do Anything — David J. Lieberman', url: '' },
    { id: 'art-psychological-warfare', title: 'The Art of Psychological Warfare — Christopher Kingler', url: '' },
    { id: 'analyze-people-kingler', title: 'How to Analyze People with Dark Psychology — Christopher Kingler', url: '' },
    { id: 'norton-ravin', title: 'Dark Psychology: Mind Control and Manipulation — Norton Ravin', url: '' },
    { id: 'joe-cooper', title: 'Dark Psychology: The Only Practical Guide — Joe Cooper', url: '' },
    { id: 'dark-psychology-202', title: 'Dark Psychology 202 — Michael Pace', url: '' },
    { id: 'manipulation-bible', title: 'Dark Psychology and Manipulation Bible — Tod Brown', url: '' },
    { id: 'gaslighting', title: 'Gaslighting - 4 Books in 1 — Various Authors', url: '' },
    { id: 'manipulation-techniques', title: 'Manipulation Techniques — David Cliff Moore', url: '' },
    { id: 'reading-body-language', title: 'Reading Body Language & Persuasion Techniques — Various Authors', url: '' },
    { id: 'secrets-and-manipulation', title: 'Dark Psychology Secrets and Manipulation — William Cooper', url: '' },
    { id: 'david-covert-mind', title: 'Dark Psychology: The Ultimate Guide — David Covert Mind', url: '' },
    { id: 'mastery-covert', title: 'Dark Psychology Mastery: 3 Books in 1 — David Covert Mind', url: '' },
    { id: 'mastery-smith', title: 'Dark Psychology Mastery — Mark Smith', url: '' },
    { id: 'analyze-people-griffith', title: 'How to Analyze People with Dark Psychology: 6 Books in 1 — Joseph Griffith', url: '' },
    { id: 'manipulation-jake-smith', title: 'Manipulation: Body Language, Dark Psychology, NLP, Mind Control — Jake Smith', url: '' },
    { id: 'louis-convert', title: 'Dark Psychology: 3 Books in 1 — Louis Convert', url: '' }
];

function normalizeDriveUrl(value) {
    if (typeof value !== 'string') return '';
    const raw = value.trim();
    if (!raw || raw.length > 2048) return '';

    let parsed;
    try {
        parsed = new URL(raw);
    } catch (error) {
        return '';
    }

    if (parsed.protocol !== 'https:') return '';
    if (parsed.username || parsed.password) return '';
    if (!DRIVE_HOSTS.has(parsed.hostname.toLowerCase())) return '';
    return parsed.toString();
}

function parseBooksJsonEnv() {
    const raw = process.env.BOOKS_JSON;
    if (!raw || !raw.trim()) return null;

    let text = raw.trim();
    if (!text.startsWith('[')) {
        // Also accept a base64-encoded JSON array for easier pasting into env dashboards.
        try {
            const decoded = Buffer.from(text, 'base64').toString('utf8').trim();
            if (decoded.startsWith('[')) text = decoded;
        } catch (error) {
            // Fall through to JSON parsing for the original value.
        }
    }

    try {
        const parsed = JSON.parse(text);
        if (!Array.isArray(parsed)) {
            throw new Error('BOOKS_JSON must be a JSON array');
        }
        return parsed;
    } catch (error) {
        console.error('[books] BOOKS_JSON is not a valid JSON array; no books are available.');
        return [];
    }
}

function normalizeBook(book) {
    if (!book || typeof book !== 'object') return null;
    const id = typeof book.id === 'string' ? book.id.trim() : '';
    const title = typeof book.title === 'string' ? book.title.trim() : '';
    const url = normalizeDriveUrl(book.url);

    if (!id || !title || !url) return null;
    return { id, title, url };
}

function getConfiguredBooks() {
    const envBooks = parseBooksJsonEnv();
    const source = envBooks === null ? BOOKS : envBooks;
    const seen = new Set();
    const configured = [];

    for (const rawBook of source) {
        const book = normalizeBook(rawBook);
        if (!book || seen.has(book.id)) continue;
        seen.add(book.id);
        configured.push(book);
    }
    return configured;
}

function getPublicBooks() {
    return getConfiguredBooks().map((book) => ({
        id: book.id,
        title: book.title
    }));
}

function findBookById(bookId) {
    if (typeof bookId !== 'string') return null;
    return getConfiguredBooks().find((book) => book.id === bookId) || null;
}

module.exports = { BOOKS, getPublicBooks, findBookById, normalizeDriveUrl };
