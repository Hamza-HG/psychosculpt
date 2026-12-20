'use strict';

const { handleError, redirect } = require('./_lib/http');
const { activateSession } = require('./_lib/session');

// Configure this URL as the AdBlueMedia Redirect URL:
//   https://<your-domain>/api/offer-return
// It marks an existing pending session cookie from /api/start as active.
module.exports = async function handler(req, res) {
    try {
        if (req.method !== 'GET' && req.method !== 'HEAD') {
            return redirect(res, '/', 302);
        }

        const activated = await activateSession(req, res);
        if (!activated) {
            return redirect(res, '/', 302);
        }

        return redirect(res, '/request-a-book', 303);
    } catch (error) {
        return handleError(res, error);
    }
};
