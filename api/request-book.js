'use strict';

const pageTemplate = require('./_lib/request-book-page');
const { handleError, redirect, setNoStoreHeaders } = require('./_lib/http');
const { getActiveSession } = require('./_lib/session');

module.exports = async function handler(req, res) {
    try {
        if (req.method !== 'GET' && req.method !== 'HEAD') {
            return redirect(res, '/', 302);
        }

        if (!getActiveSession(req)) {
            return redirect(res, '/', 302);
        }

        setNoStoreHeaders(res);
        res.statusCode = 200;
        res.setHeader('Content-Type', 'text/html; charset=utf-8');
        res.setHeader('X-Frame-Options', 'DENY');
        res.end(req.method === 'HEAD' ? undefined : pageTemplate);
    } catch (error) {
        return handleError(res, error);
    }
};
