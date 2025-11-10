/**
 * Database Operations
 */

const { Event, Result, User, Market, Template } = require('./schemas');
const ValidationUtils = require('../utils/validation');

/**
 * Generic error handler for database operations
 * @param {Error} error - The error object
 * @param {string} operation - The operation that failed
 * @throws {Error} Formatted error
 */
const handleDBError = (error, operation) => {
  console.error(`Database ${operation} error:`, error.message);
  
  if (error.name === 'ValidationError') {
    const messages = Object.values(error.errors).map(err => err.message);
    throw new Error(`Validation failed: ${messages.join(', ')}`);
  }
  
  if (error.name === 'CastError') {
    throw new Error(`Invalid ID format: ${error.value}`);
  }
  
  if (error.code === 11000) {
    throw new Error('Duplicate entry found');
  }
  
  throw new Error(`Database ${operation} failed: ${error.message}`);
};

/**
 * Event Operations
 */
const EventOps = {
  /**
   * Create a new event
   * @param {Object} eventData - Event data
   * @returns {Promise<Object>} Created event
   */
  async create(eventData) {
    try {
      const event = new Event(eventData);
      const savedEvent = await event.save();
      return savedEvent.toObject();
    } catch (error) {
      handleDBError(error, 'create event');
    }
  },

  /**
   * Find events with filters, sorting, and pagination
   * @param {Object} filters - Query filters
   * @param {Object} options - Query options (sort, limit, skip)
   * @returns {Promise<Object>} Events and metadata
   */
  async find(filters = {}, options = {}) {
    try {
      const {
        sort = { createdAt: -1 },
        limit = 10,
        skip = 0,
        populate = []
      } = options;

      const query = Event.find(filters)
        .sort(sort)
        .limit(parseInt(limit))
        .skip(parseInt(skip));

      // Add population if specified
      populate.forEach(field => {
        query.populate(field);
      });

      const [events, total] = await Promise.all([
        query.exec(),
        Event.countDocuments(filters)
      ]);

      return {
        events: events.map(event => event.toObject()),
        total,
        page: Math.floor(skip / limit) + 1,
        totalPages: Math.ceil(total / limit),
        hasNext: skip + limit < total,
        hasPrev: skip > 0
      };
    } catch (error) {
      handleDBError(error, 'find events');
    }
  },

  /**
   * Find event by ID
   * @param {string} id - Event ID
   * @returns {Promise<Object|null>} Event or null
   */
  async findById(id) {
    try {
      const event = await Event.findById(id);
      return event ? event.toObject() : null;
    } catch (error) {
      handleDBError(error, 'find event by ID');
    }
  },

  /**
   * Update event by ID
   * @param {string} id - Event ID
   * @param {Object} updateData - Update data
   * @returns {Promise<Object|null>} Updated event or null
   */
  async updateById(id, updateData) {
    try {
      const event = await Event.findByIdAndUpdate(
        id,
        { ...updateData, updatedAt: new Date() },
        { new: true, runValidators: true }
      );
      return event ? event.toObject() : null;
    } catch (error) {
      handleDBError(error, 'update event');
    }
  },

  /**
   * Delete event by ID
   * @param {string} id - Event ID
   * @returns {Promise<boolean>} Success status
   */
  async deleteById(id) {
    try {
      const result = await Event.findByIdAndDelete(id);
      return !!result;
    } catch (error) {
      handleDBError(error, 'delete event');
    }
  },

  /**
   * Get event statistics
   * @returns {Promise<Object>} Event statistics
   */
  async getStats() {
    try {
      const [total, byStatus, byCategory] = await Promise.all([
        Event.countDocuments(),
        Event.aggregate([
          { $group: { _id: '$status', count: { $sum: 1 } } }
        ]),
        Event.aggregate([
          { $group: { _id: '$category', count: { $sum: 1 } } }
        ])
      ]);

      return {
        total,
        byStatus: byStatus.reduce((acc, item) => {
          acc[item._id] = item.count;
          return acc;
        }, {}),
        byCategory: byCategory.reduce((acc, item) => {
          acc[item._id] = item.count;
          return acc;
        }, {})
      };
    } catch (error) {
      handleDBError(error, 'get event stats');
    }
  }
};

/**
 * Market Operations
 */
const MarketOps = {
  /**
   * Create a new market
   * @param {Object} marketData - Market data
   * @returns {Promise<Object>} Created market
   */
  async create(marketData) {
    try {
      const market = new Market(marketData);
      const savedMarket = await market.save();
      return savedMarket.toObject();
    } catch (error) {
      handleDBError(error, 'create market');
    }
  },

  /**
   * Find markets with filters, sorting, and pagination
   * @param {Object} filters - Query filters
   * @param {Object} options - Query options
   * @returns {Promise<Object>} Markets and metadata
   */
  async find(filters = {}, options = {}) {
    try {
      const {
        sort = { createdAt: -1 },
        limit = 10,
        skip = 0,
        populate = ['eventId']
      } = options;

      const query = Market.find(filters)
        .sort(sort)
        .limit(parseInt(limit))
        .skip(parseInt(skip));

      // Add population if specified
      populate.forEach(field => {
        query.populate(field);
      });

      const [markets, total] = await Promise.all([
        query.exec(),
        Market.countDocuments(filters)
      ]);

      return {
        markets: markets.map(market => market.toObject()),
        total,
        page: Math.floor(skip / limit) + 1,
        totalPages: Math.ceil(total / limit),
        hasNext: skip + limit < total,
        hasPrev: skip > 0
      };
    } catch (error) {
      handleDBError(error, 'find markets');
    }
  },

  /**
   * Find market by ID
   * @param {string} id - Market ID
   * @param {Array} populate - Fields to populate
   * @returns {Promise<Object|null>} Market or null
   */
  async findById(id, populate = ['eventId']) {
    try {
      let query = Market.findById(id);
      
      populate.forEach(field => {
        query = query.populate(field);
      });
      
      const market = await query.exec();
      return market ? market.toObject() : null;
    } catch (error) {
      handleDBError(error, 'find market by ID');
    }
  },

  /**
   * Update market by ID
   * @param {string} id - Market ID
   * @param {Object} updateData - Update data
   * @returns {Promise<Object|null>} Updated market or null
   */
  async updateById(id, updateData) {
    try {
      const market = await Market.findByIdAndUpdate(
        id,
        { ...updateData, updatedAt: new Date() },
        { new: true, runValidators: true }
      ).populate('eventId');
      return market ? market.toObject() : null;
    } catch (error) {
      handleDBError(error, 'update market');
    }
  },

  /**
   * Delete market by ID
   * @param {string} id - Market ID
   * @returns {Promise<boolean>} Success status
   */
  async deleteById(id) {
    try {
      const result = await Market.findByIdAndDelete(id);
      return !!result;
    } catch (error) {
      handleDBError(error, 'delete market');
    }
  },

  /**
   * Get market statistics
   * @returns {Promise<Object>} Market statistics
   */
  async getStats() {
    try {
      const [total, byStatus, byCategory, totalVolume] = await Promise.all([
        Market.countDocuments(),
        Market.aggregate([
          { $group: { _id: '$status', count: { $sum: 1 } } }
        ]),
        Market.aggregate([
          { $group: { _id: '$category', count: { $sum: 1 } } }
        ]),
        Market.aggregate([
          { $group: { _id: null, total: { $sum: '$totalVolume' } } }
        ])
      ]);

      return {
        total,
        totalVolume: totalVolume[0]?.total || 0,
        byStatus: byStatus.reduce((acc, item) => {
          acc[item._id] = item.count;
          return acc;
        }, {}),
        byCategory: byCategory.reduce((acc, item) => {
          acc[item._id] = item.count;
          return acc;
        }, {})
      };
    } catch (error) {
      handleDBError(error, 'get market stats');
    }
  }
};



/**
 * Result Operations
 */
const ResultOps = {
  /**
   * Create a new result
   * @param {Object} resultData - Result data
   * @returns {Promise<Object>} Created result
   */
  async create(resultData) {
    try {
      const result = new Result(resultData);
      const savedResult = await result.save();
      return savedResult.toObject();
    } catch (error) {
      handleDBError(error, 'create result');
    }
  },

  /**
   * Find results with filters
   * @param {Object} filters - Query filters
   * @param {Object} options - Query options
   * @returns {Promise<Object>} Results and metadata
   */
  async find(filters = {}, options = {}) {
    try {
      const {
        sort = { fetchedAt: -1 },
        limit = 10,
        skip = 0
      } = options;

      const [results, total] = await Promise.all([
        Result.find(filters)
          .sort(sort)
          .limit(parseInt(limit))
          .skip(parseInt(skip))
          .exec(),
        Result.countDocuments(filters)
      ]);

      return {
        results: results.map(result => result.toObject()),
        total,
        page: Math.floor(skip / limit) + 1,
        totalPages: Math.ceil(total / limit)
      };
    } catch (error) {
      handleDBError(error, 'find results');
    }
  },

  /**
   * Find result by ID
   * @param {string} id - Result ID
   * @returns {Promise<Object|null>} Result or null
   */
  async findById(id) {
    try {
      const result = await Result.findById(id);
      return result ? result.toObject() : null;
    } catch (error) {
      handleDBError(error, 'find result by ID');
    }
  },

  /**
   * Find result by eventId
   * @param {number} eventId - Event ID
   * @returns {Promise<Object|null>} Result or null
   */
  async findByEventId(eventId) {
    try {
      const result = await Result.findOne({ eventId }).sort({ fetchedAt: -1 });
      return result ? result.toObject() : null;
    } catch (error) {
      handleDBError(error, 'find result by event ID');
    }
  },

  /**
   * Update result by ID
   * @param {string} id - Result ID
   * @param {Object} updateData - Update data
   * @returns {Promise<Object|null>} Updated result or null
   */
  async updateById(id, updateData) {
    try {
      const result = await Result.findByIdAndUpdate(
        id,
        updateData,
        { new: true, runValidators: true }
      );
      return result ? result.toObject() : null;
    } catch (error) {
      handleDBError(error, 'update result');
    }
  },

  /**
   * Delete result by ID
   * @param {string} id - Result ID
   * @returns {Promise<boolean>} Success status
   */
  async deleteById(id) {
    try {
      const result = await Result.findByIdAndDelete(id);
      return !!result;
    } catch (error) {
      handleDBError(error, 'delete result');
    }
  },

  /**
   * Get result statistics
   * @returns {Promise<Object>} Result statistics
   */
  async getStats() {
    try {
      const [total, byStatus, byResult, submitted] = await Promise.all([
        Result.countDocuments(),
        Result.aggregate([
          { $group: { _id: '$status', count: { $sum: 1 } } }
        ]),
        Result.aggregate([
          { $group: { _id: '$result', count: { $sum: 1 } } }
        ]),
        Result.countDocuments({ submittedToChain: true })
      ]);

      return {
        total,
        submitted,
        byStatus: byStatus.reduce((acc, item) => {
          acc[item._id] = item.count;
          return acc;
        }, {}),
        byResult: byResult.reduce((acc, item) => {
          acc[item._id] = item.count;
          return acc;
        }, {})
      };
    } catch (error) {
      handleDBError(error, 'get result stats');
    }
  }
};

/**
 * User Operations
 */
const UserOps = {
  /**
   * Create a new user
   * @param {Object} userData - User data
   * @returns {Promise<Object>} Created user
   */
  async create(userData) {
    try {
      const user = new User(userData);
      const savedUser = await user.save();
      return savedUser.toObject();
    } catch (error) {
      handleDBError(error, 'create user');
    }
  },

  /**
   * Find users with filters
   * @param {Object} filters - Query filters
   * @param {Object} options - Query options
   * @returns {Promise<Object>} Users and metadata
   */
  async find(filters = {}, options = {}) {
    try {
      const {
        sort = { registeredAt: -1 },
        limit = 10,
        skip = 0
      } = options;

      const [users, total] = await Promise.all([
        User.find(filters)
          .sort(sort)
          .limit(parseInt(limit))
          .skip(parseInt(skip))
          .exec(),
        User.countDocuments(filters)
      ]);

      return {
        users: users.map(user => user.toObject()),
        total,
        page: Math.floor(skip / limit) + 1,
        totalPages: Math.ceil(total / limit)
      };
    } catch (error) {
      handleDBError(error, 'find users');
    }
  },

  /**
   * Find user by address
   * @param {string} address - User address
   * @returns {Promise<Object|null>} User or null
   */
  async findByAddress(address) {
    try {
      const user = await User.findOne({ address });
      return user ? user.toObject() : null;
    } catch (error) {
      handleDBError(error, 'find user by address');
    }
  },

  /**
   * Update user by address
   * @param {string} address - User address
   * @param {Object} updateData - Update data
   * @returns {Promise<Object|null>} Updated user or null
   */
  async updateByAddress(address, updateData) {
    try {
      const user = await User.findOneAndUpdate(
        { address },
        updateData,
        { new: true, runValidators: true }
      );
      return user ? user.toObject() : null;
    } catch (error) {
      handleDBError(error, 'update user');
    }
  },

  /**
   * Delete user by address
   * @param {string} address - User address
   * @returns {Promise<boolean>} Success status
   */
  async deleteByAddress(address) {
    try {
      const result = await User.findOneAndDelete({ address });
      return !!result;
    } catch (error) {
      handleDBError(error, 'delete user');
    }
  },

  /**
   * Get user statistics
   * @returns {Promise<Object>} User statistics
   */
  async getStats() {
    try {
      const [total, recentRegistrations] = await Promise.all([
        User.countDocuments(),
        User.countDocuments({
          registeredAt: { $gte: new Date(Date.now() - 30 * 24 * 60 * 60 * 1000) }
        })
      ]);

      return {
        total,
        recentRegistrations
      };
    } catch (error) {
      handleDBError(error, 'get user stats');
    }
  }
};

const TemplateOps = {
  async create(templateData) {
    try {
      const tpl = new Template(templateData);
      return await tpl.save();
    } catch (error) {
      handleDBError(error, 'create template');
    }
  },
  async find(filters = {}, options = {}) {
    try {
      return await Template.find(filters, null, options).exec();
    } catch (error) {
      handleDBError(error, 'find template');
    }
  },
  async findById(id) {
    try {
      return await Template.findOne({ templateId: id }).exec();
    } catch (error) {
      handleDBError(error, 'find template by id');
    }
  },
  async updateById(id, updateData) {
    try {
      return await Template.findOneAndUpdate({ templateId: id }, updateData, { new: true });
    } catch (error) {
      handleDBError(error, 'update template');
    }
  },
  async deleteById(id) {
    try {
      return !!(await Template.findOneAndDelete({ templateId: id }));
    } catch (error) {
      handleDBError(error, 'delete template');
    }
  }
};

module.exports = {
  EventOps,
  ResultOps,
  UserOps,
  MarketOps,
  handleDBError,
  TemplateOps
};