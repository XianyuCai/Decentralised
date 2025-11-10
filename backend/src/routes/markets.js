const express = require('express');
const { MarketOps } = require('../database/operations');
const ValidationUtils = require('../utils/validation');
const router = express.Router();

// GET /api/markets - Get all markets with optional filtering and pagination
router.get('/', async (req, res) => {
  try {
    const page = parseInt(req.query.page) || 1;
    const limit = parseInt(req.query.limit) || 10;
    const skip = (page - 1) * limit;
    
    // Build filter object
    const filter = {};
    if (req.query.category) {
      filter.category = req.query.category;
    }
    if (req.query.status) {
      filter.status = req.query.status;
    }
    if (req.query.active === 'true') {
      filter.status = 'active';
      filter.endDate = { $gt: new Date() };
    }
    
    // Build sort object
    const sortBy = req.query.sortBy || 'createdAt';
    const sortOrder = req.query.sortOrder === 'asc' ? 1 : -1;
    const sort = { [sortBy]: sortOrder };
    
    const markets = await MarketOps.find(filter, { skip, limit, sort });
    const total = await MarketOps.count(filter);
    
    res.json({
      success: true,
      data: markets,
      pagination: {
        page,
        limit,
        total,
        pages: Math.ceil(total / limit)
      },
      filters: {
        category: req.query.category,
        status: req.query.status,
        active: req.query.active
      }
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      message: 'Error fetching markets',
      error: error.message
    });
  }
});

// GET /api/markets/:id - Get single market
router.get('/:id', async (req, res) => {
  try {
    const market = await MarketOps.findById(req.params.id);
    
    if (!market) {
      return res.status(404).json({
        success: false,
        message: 'Market not found'
      });
    }
    
    res.json({
      success: true,
      data: market
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      message: 'Error fetching market',
      error: error.message
    });
  }
});

// POST /api/markets - Create new market
router.post('/', async (req, res) => {
  try {
    const marketData = {
      title: ValidationUtils.sanitizeString(req.body.title),
      description: ValidationUtils.sanitizeString(req.body.description),
      category: req.body.category || 'general',
      creator: req.body.creator || '',
      endDate: req.body.endDate ? new Date(req.body.endDate) : null,
      eventId: req.body.eventId || null,
      options: req.body.options || ['yes', 'no'],
      odds: req.body.odds || { yes: 2.0, no: 2.0 }
    };
    
    const newMarket = await MarketOps.create(marketData);
    
    res.status(201).json({
      success: true,
      data: newMarket,
      message: 'Market created successfully'
    });
  } catch (error) {
    res.status(400).json({
      success: false,
      message: 'Error creating market',
      error: error.message
    });
  }
});


// PUT /api/markets/:id - Update market
router.put('/:id', async (req, res) => {
  try {
    const updateData = {};
    
    if (req.body.title) {
      updateData.title = ValidationUtils.sanitizeString(req.body.title);
    }
    if (req.body.description) {
      updateData.description = ValidationUtils.sanitizeString(req.body.description);
    }
    if (req.body.category) {
      updateData.category = req.body.category;
    }
    if (req.body.status) {
      updateData.status = req.body.status;
    }
    if (req.body.endDate) {
      updateData.endDate = new Date(req.body.endDate);
    }
    if (req.body.options) {
      updateData.options = req.body.options;
    }
    if (req.body.odds) {
      updateData.odds = req.body.odds;
    }
    
    updateData.updatedAt = new Date();
    
    const updatedMarket = await MarketOps.updateById(req.params.id, updateData);
    
    if (!updatedMarket) {
      return res.status(404).json({
        success: false,
        message: 'Market not found'
      });
    }
    
    res.json({
      success: true,
      data: updatedMarket,
      message: 'Market updated successfully'
    });
  } catch (error) {
    res.status(400).json({
      success: false,
      message: 'Error updating market',
      error: error.message
    });
  }
});

// POST /api/markets/:id/resolve - Resolve market
router.post('/:id/resolve', async (req, res) => {
  try {
    const market = await MarketOps.findById(req.params.id);
    
    if (!market) {
      return res.status(404).json({
        success: false,
        message: 'Market not found'
      });
    }
    
    if (market.status === 'resolved') {
      return res.status(400).json({
        success: false,
        message: 'Market is already resolved'
      });
    }
    
    const { outcome } = req.body;
    if (!outcome || !market.options.includes(outcome)) {
      return res.status(400).json({
        success: false,
        message: 'Invalid outcome'
      });
    }
    
    // Update market status
    const resolvedMarket = await MarketOps.updateById(req.params.id, {
      status: 'resolved',
      resolution: outcome,
      resolvedAt: new Date(),
      updatedAt: new Date()
    });
    
    res.json({
      success: true,
      data: resolvedMarket,
      message: `Market resolved with outcome: ${outcome}`
    });
  } catch (error) {
    res.status(400).json({
      success: false,
      message: 'Error resolving market',
      error: error.message
    });
  }
});

// DELETE /api/markets/:id - Delete market
router.delete('/:id', async (req, res) => {
  try {
    const market = await MarketOps.findById(req.params.id);
    
    if (!market) {
      return res.status(404).json({
        success: false,
        message: 'Market not found'
      });
    }
    
    // Delete the market
    await MarketOps.deleteById(req.params.id);
    
    res.json({
      success: true,
      message: 'Market deleted successfully'
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      message: 'Error deleting market',
      error: error.message
    });
  }
});

// GET /api/markets/meta/stats - Get markets statistics
router.get('/meta/stats', async (req, res) => {
  try {
    const stats = await MarketOps.getStats();
    
    res.json({
      success: true,
      data: {
        markets: stats
      }
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      message: 'Error fetching statistics',
      error: error.message
    });
  }
});

module.exports = router;