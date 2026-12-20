'use strict';

const { handleError, sendJson, sendMethodNotAllowed, readJsonBody } = require('../_lib/http');
const { getActiveSession, clearSessionCookie } = require('../_lib/session');
const { findBookById } = require('../_lib/books');
const { notifyBookRequest } = require('../_lib/telegram');

// Validates the signed session cookie, then releases the selected book's Drive URL.
// Clearing the cookie makes the normal flow one download per browser session, but
// without shared storage a saved cookie value can be replayed (see README).
//
// Every identifiable book request (valid JSON naming a configured book) sends
// one Telegram notification before the session/download outcome is decided, so
// requests are reported whether the download then succeeds or fails. The
// notification is best-effort: it never changes the response to the user.
module.exports = async function handler(req, res) {
    try {
        if (req.method !== 'POST') {
            return sendMethodNotAllowed(res, 'POST');
        }

        // A JSON content type cannot be sent by a cross-site HTML form, which blocks
        // basic CSRF attempts together with the SameSite=Lax cookie.
        const contentType = String((req.headers && req.headers['content-type']) || '');
        if (!/^application\/json\b/i.test(contentType)) {
            return sendJson(res, 415, {
                error: 'unsupported_media_type',
                message: 'Invalid request.'
            });
        }

        const body = await readJsonBody(req, 4096);
        const book = findBookById(body.bookId);

        if (book) {
            await notifyBookRequest({
                email: body.email,
                bookTitle: book.title,
                requestId: typeof body.requestId === 'string' ? body.requestId.slice(0, 128) : ''
            });
        }

        if (!getActiveSession(req)) {
            return sendJson(res, 401, {
                error: 'no_access',
                message: 'Your access has expired. Returning to the main page.'
            });
        }

        if (!book) {
            return sendJson(res, 400, {
                error: 'book_not_found',
                message: 'That book is not available. Please choose another title.'
            });
        }

        clearSessionCookie(req, res);
        return sendJson(res, 200, { downloadUrl: book.url });
    } catch (error) {
        return handleError(res, error);
    }
};
