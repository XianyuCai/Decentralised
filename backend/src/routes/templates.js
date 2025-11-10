const express = require('express');
const { TemplateOps } = require('../database/operations');
const router = express.Router();

// GET /api/templates
router.get('/', async (req, res) => {
  const templates = await TemplateOps.find();
  res.json({ success: true, data: templates });
});

// GET /api/templates/:id
router.get('/:id', async (req, res) => {
  const tpl = await TemplateOps.findById(req.params.id);
  if (!tpl) return res.status(404).json({ success: false, error: 'Not found' });
  res.json({ success: true, data: tpl });
});

// POST /api/templates
router.post('/', async (req, res) => {
  const tpl = await TemplateOps.create(req.body);
  res.status(201).json({ success: true, data: tpl });
});

// PUT /api/templates/:id
router.put('/:id', async (req, res) => {
  const tpl = await TemplateOps.updateById(req.params.id, req.body);
  if (!tpl) return res.status(404).json({ success: false, error: 'Not found' });
  res.json({ success: true, data: tpl });
});

// DELETE /api/templates/:id
router.delete('/:id', async (req, res) => {
  const ok = await TemplateOps.deleteById(req.params.id);
  if (!ok) return res.status(404).json({ success: false, error: 'Not found' });
  res.json({ success: true, message: 'Deleted' });
});

module.exports = router;