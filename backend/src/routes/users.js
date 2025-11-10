/**
 * Users Routes
 * Handles user management operations
 */

const express = require('express');
const { UserOps } = require('../database/operations');
const router = express.Router();

/**
 * GET /api/users
 * Get all users with optional filtering
 */
router.get('/', async (req, res) => {
  try {
    const {
      address,
      nickname,
      page = 1,
      limit = 10,
      sort = 'registeredAt',
      order = 'desc'
    } = req.query;

    // Build filters
    const filters = {};
    if (address) {
      filters.address = { $regex: address, $options: 'i' };
    }
    if (nickname) {
      filters.nickname = { $regex: nickname, $options: 'i' };
    }

    // Build options
    const options = {
      limit: parseInt(limit),
      skip: (parseInt(page) - 1) * parseInt(limit),
      sort: { [sort]: order === 'desc' ? -1 : 1 }
    };

    const data = await UserOps.find(filters, options);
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
 * GET /api/users/:address
 * Get user by wallet address
 */
router.get('/:address', async (req, res) => {
  try {
    const { address } = req.params;
    const user = await UserOps.findByAddress(address);
    
    if (!user) {
      return res.status(404).json({
        success: false,
        error: 'User not found'
      });
    }

    res.json({
      success: true,
      data: user
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
});

/**
 * POST /api/users
 * Create a new user or register wallet
 */
router.post('/', async (req, res) => {
  try {
    const userData = {
      ...req.body,
      registeredAt: new Date()
    };

    // Check if user already exists
    const existingUser = await UserOps.findByAddress(userData.address);
    if (existingUser) {
      return res.status(409).json({
        success: false,
        error: 'User with this address already exists'
      });
    }

    const user = await UserOps.create(userData);
    res.status(201).json({
      success: true,
      data: user
    });
  } catch (error) {
    res.status(400).json({
      success: false,
      error: error.message
    });
  }
});

/**
 * PUT /api/users/:address
 * Update user by wallet address
 */
router.put('/:address', async (req, res) => {
  try {
    const { address } = req.params;
    
    // Don't allow address updates
    const updateData = { ...req.body };
    delete updateData.address;
    delete updateData.registeredAt;

    const user = await UserOps.updateByAddress(address, updateData);
    
    if (!user) {
      return res.status(404).json({
        success: false,
        error: 'User not found'
      });
    }

    res.json({
      success: true,
      data: user
    });
  } catch (error) {
    res.status(400).json({
      success: false,
      error: error.message
    });
  }
});

/**
 * DELETE /api/users/:address
 * Delete user by wallet address
 */
router.delete('/:address', async (req, res) => {
  try {
    const { address } = req.params;
    const success = await UserOps.deleteByAddress(address);
    
    if (!success) {
      return res.status(404).json({
        success: false,
        error: 'User not found'
      });
    }

    res.json({
      success: true,
      message: 'User deleted successfully'
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
});

/**
 * GET /api/users/stats
 * Get user statistics
 */
router.get('/stats', async (req, res) => {
  try {
    const stats = await UserOps.getStats();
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

/**
 * POST /api/users/:address/connect
 * Connect/register wallet (alternative endpoint)
 */
router.post('/:address/connect', async (req, res) => {
  try {
    const { address } = req.params;
    const { nickname } = req.body;

    // Check if user already exists
    let user = await UserOps.findByAddress(address);
    
    if (user) {
      // User exists, return existing user
      return res.json({
        success: true,
        data: user,
        message: 'Wallet already connected'
      });
    }

    // Create new user
    const userData = {
      address,
      nickname: nickname || `User_${address.slice(-6)}`,
      registeredAt: new Date()
    };

    user = await UserOps.create(userData);
    res.status(201).json({
      success: true,
      data: user,
      message: 'Wallet connected successfully'
    });
  } catch (error) {
    res.status(400).json({
      success: false,
      error: error.message
    });
  }
});

module.exports = router;