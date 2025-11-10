const express = require('express');
const { ResultOps } = require('../database/operations');
const router = express.Router();

/**
 * GET /api/results
 * Get all results with optional filtering
 */
router.get('/', async (req, res) => {
  try {
    const {
      eventId,
      status,
      result,
      submittedToChain,
      page = 1,
      limit = 10,
      sort = 'fetchedAt',
      order = 'desc'
    } = req.query;

    // Build filters
    const filters = {};
    if (eventId) filters.eventId = parseInt(eventId);
    if (status) filters.status = status;
    if (result) filters.result = result;
    if (submittedToChain !== undefined) {
      filters.submittedToChain = submittedToChain === 'true';
    }

    // Build options
    const options = {
      limit: parseInt(limit),
      skip: (parseInt(page) - 1) * parseInt(limit),
      sort: { [sort]: order === 'desc' ? -1 : 1 }
    };

    const data = await ResultOps.find(filters, options);
    res.json({
      success: true,
      data
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
});

/**
 * Get latest result for a specific event
 */
router.get('/event/:eventId', async (req, res) => {
  try {
    const { eventId } = req.params;
    const result = await ResultOps.findByEventId(parseInt(eventId));
    
    if (!result) {
      return res.status(404).json({
        success: false,
        error: 'Result not found for this event'
      });
    }

    res.json({
      success: true,
      data: result
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
});



/**
 * Get result by ID
 */
router.get('/:id', async (req, res) => {
  try {
    const { id } = req.params;
    const result = await ResultOps.findById(id);
    
    if (!result) {
      return res.status(404).json({
        success: false,
        error: 'Result not found'
      });
    }

    res.json({
      success: true,
      data: result
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
});

/**
 * POST /api/results
 * Create a new result
 */
router.post('/', async (req, res) => {
  try {
    const resultData = {
      ...req.body,
      fetchedAt: new Date()
    };

    const result = await ResultOps.create(resultData);
    res.status(201).json({
      success: true,
      data: result
    });
  } catch (error) {
    res.status(400).json({
      success: false,
      error: error.message
    });
  }
});

/**
 * PUT /api/results/:id
 * Update result by ID
 */
router.put('/:id', async (req, res) => {
  try {
    const { id } = req.params;
    const result = await ResultOps.updateById(id, req.body);
    
    if (!result) {
      return res.status(404).json({
        success: false,
        error: 'Result not found'
      });
    }

    res.json({
      success: true,
      data: result
    });
  } catch (error) {
    res.status(400).json({
      success: false,
      error: error.message
    });
  }
});

/**
 * DELETE /api/results/:id
 * Delete result by ID
 */
router.delete('/:id', async (req, res) => {
  try {
    const { id } = req.params;
    const success = await ResultOps.deleteById(id);
    
    if (!success) {
      return res.status(404).json({
        success: false,
        error: 'Result not found'
      });
    }

    res.json({
      success: true,
      message: 'Result deleted successfully'
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
});

/**
 * GET /api/results/stats
 * Get result statistics
 */
router.get('/stats', async (req, res) => {
  try {
    const stats = await ResultOps.getStats();
    res.json({
      success: true,
      data: stats
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
});

module.exports = router;