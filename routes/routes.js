const express = require('express');
const axios   = require('axios');
const qs      = require('querystring');
const router  = express.Router();

// ── Config Kismet API ────────────────────────
const KISMET_HOST = process.env.KISMET_HOST || '192.168.56.103';
const KISMET_PORT = process.env.KISMET_PORT || 2501;
const KISMET_USER = process.env.KISMET_USER || 'kismet';
const KISMET_PASS = process.env.KISMET_PASS || 'kismet';

const KISMET_BASE = `http://${KISMET_HOST}:${KISMET_PORT}`;
const AUTH = { username: KISMET_USER, password: KISMET_PASS };

// ── Helper ───────────────────────────────────
async function kismetGet(endpoint) {
  const res = await axios.get(`${KISMET_BASE}${endpoint}`, {
    auth: AUTH,
    timeout: 8000,
    headers: { 'Content-Type': 'application/json' },
  });
  return res.data;
}

async function kismetPost(endpoint, payload, asForm = false) {
  const config = {
    auth: AUTH,
    timeout: 8000,
    headers: {},
  };

  let body;
  if (asForm) {
    config.headers['Content-Type'] = 'application/x-www-form-urlencoded';
    body = qs.stringify({ json: JSON.stringify(payload) });
  } else {
    config.headers['Content-Type'] = 'application/json';
    body = payload;
  }

  const res = await axios.post(`${KISMET_BASE}${endpoint}`, body, config);
  return res.data;
}

// ────────────────────────────────────────────
//  PÁGINA PRINCIPAL — renderiza a view EJS
// ────────────────────────────────────────────

// GET /kismet/monitor
router.get('/monitor', (req, res) => {
  res.render('includes/kismet_dashboard');
});

// GET /kismet/suporte
router.get('/suporte', (req, res) => {
  res.render('includes/kismet_dashboard');
});

// ────────────────────────────────────────────
//  API ROUTES — retornam JSON para o frontend
// ────────────────────────────────────────────

// ── STATUS DO KISMET ─────────────────────────
router.get('/api/status', async (req, res) => {
  try {

    const data = await kismetGet('/system/status.json');

    res.json({
      version      : data['kismet.system.version']           ?? 'N/A',
      server_name  : data['kismet.system.server_name']       ?? 'N/A',
      uptime       : data['kismet.system.uptime']            ?? 0,
      devices      : data['kismet.system.devices.count']     ?? data['kismet.system.devices'] ?? 0,
      packets_total: data['kismet.system.packets.total']     ?? 0,
      packets_rate : data['kismet.system.packets.rate']      ?? 0,
    });

  } catch (err) {

    console.error('[/api/status]', err.message);

    res.status(502).json({
      error: 'Não foi possível conectar ao Kismet',
      detail: err.message
    });

  }
});


// ── FONTES DE CAPTURA ────────────────────────
router.get('/api/sources', async (req, res) => {
  try {

    const data  = await kismetGet('/datasource/all_sources.json');

    const lista = Array.isArray(data)
      ? data
      : (data['datasource.list'] ?? []);

    res.json(lista.map(f => ({
      name     : f['kismet.datasource.name']      ?? 'N/A',
      interface: f['kismet.datasource.interface'] ?? 'N/A',
      running  : !!f['kismet.datasource.running'],
      packets  : f['kismet.datasource.num_packets'] ?? 0,
    })));

  } catch (err) {

    console.error('[/api/sources]', err.message);

    res.status(502).json({ error: err.message });

  }
});


// ── REDES WIFI ───────────────────────────────
router.get('/api/wifi', async (req, res) => {
  try {

    const payload = {
      fields: [
        'kismet.device.base.name',
        'kismet.device.base.macaddr',
        'kismet.device.base.channel',
        'kismet.device.base.signal/kismet.common.signal.last_signal',
        'kismet.device.base.manuf',
        'kismet.device.base.packets.total',
        'dot11.device.num_associated_clients',
        'kismet.device.base.last_time',
        'kismet.device.base.phyname'
      ],
      sort: 'kismet.device.base.last_time',
      sort_dir: 'desc',
      length: 200,
    };

    const data = await kismetPost(
      '/devices/views/all/devices.json',
      payload,
      true
    );

    const list = Array.isArray(data) ? data : [];

    res.json(list
      .filter(d => d['kismet.device.base.phyname'] === 'IEEE802.11')
      .map(d => ({
      ssid : d['kismet.device.base.name'] || '<oculto>',
      bssid : d['kismet.device.base.macaddr'] ?? 'N/A',
      channel : d['kismet.device.base.channel'] ?? '?',
      signal : d['kismet.device.base.signal/kismet.common.signal.last_signal'] ?? -100,
      vendor : d['kismet.device.base.manuf'] ?? 'Desconhecido',
      packets : d['kismet.device.base.packets.total'] ?? 0,
      clients : d['dot11.device.num_associated_clients'] ?? 0,
      last_seen : d['kismet.device.base.last_time'] ?? 0
    })));

  } catch (err) {

    console.error('[/api/wifi]', err.message);

    res.status(502).json({ error: err.message });

  }
});


// ── TODOS DISPOSITIVOS ───────────────────────
router.get('/api/devices', async (req, res) => {
  try {

    const payload = {

      fields: [
        'kismet.device.base.macaddr',
        'kismet.device.base.phyname',
        'kismet.device.base.type',
        'kismet.device.base.signal/kismet.common.signal.last_signal',
        'kismet.device.base.manuf',
        'kismet.device.base.packets.total',
        'kismet.device.base.last_time'
      ],

      sort: 'kismet.device.base.last_time',
      sort_dir: 'desc',
      length: 200

    };

    const data = await kismetPost(
      '/devices/views/all/devices.json',
      payload,
      true
    );

    const list = Array.isArray(data) ? data : (data.data || []);

    res.json(list.map(d => ({

      mac : d['kismet.device.base.macaddr'] ?? 'N/A',

      phy : d['kismet.device.base.phyname'] ?? '?',

      type : d['kismet.device.base.type'] ?? '?',

      signal :
        d['kismet.device.base.signal/kismet.common.signal.last_signal']
        ?? -100,

      vendor : d['kismet.device.base.manuf'] ?? 'Desconhecido',

      packets :
        d['kismet.device.base.packets.total'] ?? 0,

      last_seen :
        d['kismet.device.base.last_time'] ?? 0

    })));

  } catch (err) {

    console.error('[/api/devices]', err.message);

    res.status(502).json({ error: err.message });

  }
});


module.exports = router;
