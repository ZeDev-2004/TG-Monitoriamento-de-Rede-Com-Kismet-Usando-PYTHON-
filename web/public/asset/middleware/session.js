const session = require('express-session');

// ── Configuração de sessão ───────────────────
const sessionMiddleware = session({
  secret           : process.env.SESSION_SECRET || 'kismonitor_secret',
  resave           : false,
  saveUninitialized: false,
  cookie: {
    httpOnly: true,
    maxAge  : 1000 * 60 * 60 * 8, // 8 horas
    secure  : process.env.NODE_ENV === 'production',
  },
});

module.exports = sessionMiddleware;
