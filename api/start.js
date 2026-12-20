'use strict';

const { handleError, sendJson, sendMethodNotAllowed } = require('./_lib/http');
const { startSession } = require('./_lib/session');

module.exports = async function handler(req, res) {
    try {
        if (req.method !== 'POST') {
            return sendMethodNotAllowed(res, 'POST');
        }

        startSession(req, res);
        return sendJson(res, 200, { ok: true });
    } catch (error) {
        return handleError(res, error);
    }
};
