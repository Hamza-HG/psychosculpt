'use strict';

const { handleError, sendJson, sendMethodNotAllowed } = require('./_lib/http');
const { getActiveSession } = require('./_lib/session');
const { getPublicBooks } = require('./_lib/books');

module.exports = async function handler(req, res) {
    try {
        if (req.method !== 'GET') {
            return sendMethodNotAllowed(res, 'GET');
        }

        if (!getActiveSession(req)) {
            return sendJson(res, 401, {
                error: 'no_access',
                message: 'Your access has expired. Returning to the main page.'
            });
        }

        // Only public IDs and display names leave the server. Never include Drive URLs.
        return sendJson(res, 200, { books: getPublicBooks() });
    } catch (error) {
        return handleError(res, error);
    }
};
