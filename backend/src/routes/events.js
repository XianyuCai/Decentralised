const express = require('express');
const { EventOps } = require('../database/operations');
const ValidationUtils = require('../utils/validation');
const router = express.Router();

// GET /api/events - Get all events with optional filtering and pagination
router.get('/', async (req, res) => {
  try {
    // Build filters
    const filters = {};
    
    if (req.query.category) {
      filters.category = req.query.category;
    }
    
    if (req.query.status) {
      filters.status = req.query.status;
    }
    
    if (req.query.creator) {
      filters.creator = req.query.creator;
    }
    
    if (req.query.eventId !== undefined && req.query.eventId !== null && req.query.eventId !== '') {
      filters.eventId = req.query.eventId;
    }
    
    // Filter by active events only
    if (req.query.active === 'true') {
      const currentDate = new Date();
      console.log('Applying active filter with proper Date comparison');
      console.log('Current date:', currentDate.toISOString());
      
      // Since isActive is a virtual field, we need to filter by deadline directly
      Object.assign(filters, {
        deadline: { $gt: currentDate }
      });
      console.log('Applied filters:', JSON.stringify(filters, null, 2));
    }
    
    // Search by title or description
    if (req.query.search) {
      filters.$or = [
        { title: { $regex: req.query.search, $options: 'i' } },
        { description: { $regex: req.query.search, $options: 'i' } }
      ];
    }
    
    // Build options
    const options = {
      page: parseInt(req.query.page) || 1,
      limit: Math.min(parseInt(req.query.limit) || 10, 50), // Max 50 items per page
      skip: ((parseInt(req.query.page) || 1) - 1) * (parseInt(req.query.limit) || 10)
    };
    
    // Sort options
    const sortBy = req.query.sortBy || 'createdAt';
    const sortOrder = req.query.sortOrder === 'asc' ? 1 : -1;
    options.sort = { [sortBy]: sortOrder };
    
    const result = await EventOps.find(filters, options);
    
    console.log('Query result:', {
      totalFound: result.total,
      eventsCount: result.events.length,
      events: result.events.map(e => ({ eventId: e.eventId, deadline: e.deadline, isActive: e.isActive }))
    });
    
    res.json({
      success: true,
      data: result.events,
      pagination: {
        page: result.page,
        limit: parseInt(req.query.limit) || 10,
        total: result.total,
        totalPages: result.totalPages,
        hasNext: result.hasNext,
        hasPrev: result.hasPrev
      },
      filters: {
        category: req.query.category,
        status: req.query.status,
        creator: req.query.creator,
        active: req.query.active,
        search: req.query.search
      }
    });
  } catch (error) {
    console.error('Error fetching events:', error);
    res.status(500).json({
      success: false,
      message: 'Error fetching events',
      error: error.message
    });
  }
});

// GET /api/events/stats - Get event statistics
router.get('/stats', async (req, res) => {
  try {
    const stats = await EventOps.getStats();
    
    res.json({
      success: true,
      data: stats
    });
  } catch (error) {
    console.error('Error fetching event stats:', error);
    res.status(500).json({
      success: false,
      message: 'Error fetching event statistics',
      error: error.message
    });
  }
});

// GET /api/events/categories - Get available categories
router.get('/categories', async (req, res) => {
  try {
    // Get distinct categories from database
    const categories = await EventOps.find({}, { limit: 1000 })
      .then(result => {
        const uniqueCategories = [...new Set(result.events.map(event => event.category))];
        return uniqueCategories.filter(cat => cat); // Remove empty categories
      });
    
    res.json({
      success: true,
      data: categories
    });
  } catch (error) {
    console.error('Error fetching categories:', error);
    res.status(500).json({
      success: false,
      message: 'Error fetching categories',
      error: error.message
    });
  }
});

// GET /api/events/:id - Get single event
router.get('/:id', async (req, res) => {
  try {
    const event = await EventOps.findById(req.params.id);
    
    if (!event) {
      return res.status(404).json({
        success: false,
        message: 'Event not found'
      });
    }
    
    res.json({
      success: true,
      data: event
    });
  } catch (error) {
    console.error('Error fetching event:', error);
    
    if (error.message.includes('Invalid ID format')) {
      return res.status(400).json({
        success: false,
        message: 'Invalid event ID format',
        error: error.message
      });
    }
    
    res.status(500).json({
      success: false,
      message: 'Error fetching event',
      error: error.message
    });
  }
});

// POST /api/events - Create new event
router.post('/', async (req, res) => {
  try {
    // Validate required fields
    const requiredFields = ['title', 'description', 'category', 'endDate', 'creator'];
    const missingFields = requiredFields.filter(field => !req.body[field]);
    
    if (missingFields.length > 0) {
      return res.status(400).json({
        success: false,
        message: `Missing required fields: ${missingFields.join(', ')}`
      });
    }
    
    // Validate data using ValidationUtils
    const validationErrors = [];
    
    if (!ValidationUtils.isValidString(req.body.title, 3, 200)) {
      validationErrors.push('Title must be between 3 and 200 characters');
    }
    
    if (!ValidationUtils.isValidString(req.body.description, 10, 1000)) {
      validationErrors.push('Description must be between 10 and 1000 characters');
    }
    
    if (!ValidationUtils.isValidMarketCategory(req.body.category)) {
      validationErrors.push('Invalid category');
    }
    
    if (!ValidationUtils.isValidEthereumAddress(req.body.creator)) {
      validationErrors.push('Invalid creator address');
    }
    
    if (!ValidationUtils.isValidFutureDate(req.body.endDate)) {
      validationErrors.push('End date must be in the future');
    }
    
    if (validationErrors.length > 0) {
      return res.status(400).json({
        success: false,
        message: 'Validation failed',
        errors: validationErrors
      });
    }
    
    // Prepare event data
    const eventData = {
      title: ValidationUtils.sanitizeString(req.body.title),
      description: ValidationUtils.sanitizeString(req.body.description),
      // Map category to type for EventSchema compatibility
      type: req.body.type || (req.body.category === 'weather' ? 'weather' : req.body.category === 'finance' ? 'finance' : 'sports'),
      // Map endDate to deadline for EventSchema compatibility
      deadline: new Date(req.body.deadline || req.body.endDate),
      // Blockchain related fields
      eventId: req.body.eventId !== undefined ? req.body.eventId : null,
      source: req.body.source || null,
      apiQueryParams: req.body.apiQueryParams || null,
      marketContractAddress: req.body.marketContractAddress || null
    };
    
    const event = await EventOps.create(eventData);
    
    res.status(201).json({
      success: true,
      message: 'Event created successfully',
      data: event
    });
  } catch (error) {
    console.error('Error creating event:', error);
    
    if (error.message.includes('Validation failed')) {
      return res.status(400).json({
        success: false,
        message: 'Validation failed',
        error: error.message
      });
    }
    
    res.status(500).json({
      success: false,
      message: 'Error creating event',
      error: error.message
    });
  }
});

// PUT /api/events/:id - Update event
router.put('/:id', async (req, res) => {
  try {
    // Validate data if provided
    const validationErrors = [];
    
    if (req.body.title && !ValidationUtils.isValidString(req.body.title, 3, 200)) {
      validationErrors.push('Title must be between 3 and 200 characters');
    }
    
    if (req.body.description && !ValidationUtils.isValidString(req.body.description, 10, 1000)) {
      validationErrors.push('Description must be between 10 and 1000 characters');
    }
    
    if (req.body.category && !ValidationUtils.isValidCategory(req.body.category)) {
      validationErrors.push('Invalid category');
    }
    
    if (req.body.creator && !ValidationUtils.isValidEthereumAddress(req.body.creator)) {
      validationErrors.push('Invalid creator address');
    }
    
    if (req.body.endDate && !ValidationUtils.isValidFutureDate(req.body.endDate)) {
      validationErrors.push('End date must be in the future');
    }
    
    if (validationErrors.length > 0) {
      return res.status(400).json({
        success: false,
        message: 'Validation failed',
        errors: validationErrors
      });
    }
    
    // Prepare update data
    const updateData = {};
    
    if (req.body.title) updateData.title = ValidationUtils.sanitizeString(req.body.title);
    if (req.body.description) updateData.description = ValidationUtils.sanitizeString(req.body.description);
    if (req.body.category) updateData.category = req.body.category;
    if (req.body.status) updateData.status = req.body.status;
    if (req.body.endDate) updateData.endDate = new Date(req.body.endDate);
    if (req.body.tags) updateData.tags = Array.isArray(req.body.tags) ? req.body.tags : [];
    
    // Handle eventId (including 0 as a valid value)
    if (req.body.eventId !== undefined && req.body.eventId !== null) updateData.eventId = req.body.eventId;
    
    // Oracle resolution fields
    if (req.body.isResolved !== undefined) updateData.isResolved = req.body.isResolved;
    if (req.body.resolvedAt) updateData.resolvedAt = req.body.resolvedAt;
    if (req.body.resolutionResult !== undefined) updateData.resolutionResult = req.body.resolutionResult;
    if (req.body.resolutionTxHash) updateData.resolutionTxHash = req.body.resolutionTxHash;
    if (req.body.apiQueryParams) updateData.apiQueryParams = req.body.apiQueryParams;
    
    const event = await EventOps.updateById(req.params.id, updateData);
    
    if (!event) {
      return res.status(404).json({
        success: false,
        message: 'Event not found'
      });
    }
    
    res.json({
      success: true,
      message: 'Event updated successfully',
      data: event
    });
  } catch (error) {
    console.error('Error updating event:', error);
    
    if (error.message.includes('Invalid ID format')) {
      return res.status(400).json({
        success: false,
        message: 'Invalid event ID format',
        error: error.message
      });
    }
    
    if (error.message.includes('Validation failed')) {
      return res.status(400).json({
        success: false,
        message: 'Validation failed',
        error: error.message
      });
    }
    
    res.status(500).json({
      success: false,
      message: 'Error updating event',
      error: error.message
    });
  }
});

// DELETE /api/events/:id - Delete event
router.delete('/:id', async (req, res) => {
  try {
    const deleted = await EventOps.deleteById(req.params.id);
    
    if (!deleted) {
      return res.status(404).json({
        success: false,
        message: 'Event not found'
      });
    }
    
    res.json({
      success: true,
      message: 'Event deleted successfully'
    });
  } catch (error) {
    console.error('Error deleting event:', error);
    
    if (error.message.includes('Invalid ID format')) {
      return res.status(400).json({
        success: false,
        message: 'Invalid event ID format',
        error: error.message
      });
    }
    
    res.status(500).json({
      success: false,
      message: 'Error deleting event',
      error: error.message
    });
  }
});

module.exports = router;