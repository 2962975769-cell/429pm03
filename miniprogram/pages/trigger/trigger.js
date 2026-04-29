const app = getApp()

Page({
  data: {
    capsuleId: null,
    selectedType: '',
    config: {},
    today: '',
    triggerTypes: [
      { type: 'date', icon: '📅', title: '指定日期', desc: '在未来的某一天解锁' },
      { type: 'location', icon: '📍', title: 'GPS地点', desc: '到达指定地点时解锁' },
      { type: 'weather', icon: '🌧️', title: '天气条件', desc: '特定天气时解锁' },
      { type: 'steps', icon: '👣', title: '步数触发', desc: '达到一定步数时解锁' },
      { type: 'combined', icon: '🎯', title: '组合条件', desc: '多个条件组合触发' }
    ],
    weatherOptions: [
      { value: 'sunny', label: '晴天', icon: '☀️' },
      { value: 'cloudy', label: '多云', icon: '⛅' },
      { value: 'rainy', label: '雨天', icon: '🌧️' },
      { value: 'snowy', label: '雪天', icon: '❄️' },
      { value: 'windy', label: '大风', icon: '💨' },
      { value: 'foggy', label: '雾霾', icon: '🌫️' }
    ]
  },

  onLoad(options) {
    const today = app.formatDate(new Date())
    this.setData({ 
      today,
      capsuleId: options.capsuleId ? parseInt(options.capsuleId) : null
    })
  },

  selectType(e) {
    const type = e.currentTarget.dataset.type
    this.setData({ 
      selectedType: type,
      config: {
        combined_operator: 'AND'
      }
    })
  },

  onDateChange(e) {
    this.setData({
      'config.target_date': e.detail.value
    })
  },

  onTimeChange(e) {
    this.setData({
      'config.target_time': e.detail.value
    })
  },

  chooseLocation() {
    const that = this
    
    wx.chooseLocation({
      success(res) {
        that.setData({
          'config.location_lat': res.latitude,
          'config.location_lng': res.longitude,
          'config.location_name': res.name,
          'config.location_radius': 100
        })
      },
      fail(err) {
        if (err.errMsg.includes('auth deny')) {
          wx.showModal({
            title: '需要位置权限',
            content: '请在设置中开启位置权限',
            confirmText: '去设置',
            success(res) {
              if (res.confirm) {
                wx.openSetting()
              }
            }
          })
        }
      }
    })
  },

  onRadiusChange(e) {
    this.setData({
      'config.location_radius': e.detail.value
    })
  },

  selectWeather(e) {
    const value = e.currentTarget.dataset.value
    this.setData({
      'config.weather_condition': value
    })
  },

  onWeatherTimeStartChange(e) {
    this.setData({
      'config.weather_time_start': e.detail.value
    })
  },

  onWeatherTimeEndChange(e) {
    this.setData({
      'config.weather_time_end': e.detail.value
    })
  },

  onStepsChange(e) {
    const value = parseInt(e.detail.value) || 0
    this.setData({
      'config.steps_threshold': value
    })
  },

  setStepsPreset(e) {
    const steps = parseInt(e.currentTarget.dataset.steps)
    this.setData({
      'config.steps_threshold': steps
    })
  },

  setOperator(e) {
    const operator = e.currentTarget.dataset.operator
    this.setData({
      'config.combined_operator': operator
    })
  },

  async saveTrigger() {
    const { selectedType, config, capsuleId } = this.data
    
    if (!capsuleId) {
      wx.showToast({ title: '缺少胶囊信息', icon: 'none' })
      return
    }
    
    let isValid = true
    let errorMsg = ''
    
    if (selectedType === 'date') {
      if (!config.target_date) {
        isValid = false
        errorMsg = '请选择解锁日期'
      }
    } else if (selectedType === 'location') {
      if (!config.location_name) {
        isValid = false
        errorMsg = '请选择解锁地点'
      }
    } else if (selectedType === 'weather') {
      if (!config.weather_condition) {
        isValid = false
        errorMsg = '请选择天气条件'
      }
    } else if (selectedType === 'steps') {
      if (!config.steps_threshold || config.steps_threshold <= 0) {
        isValid = false
        errorMsg = '请输入有效的步数'
      }
    }
    
    if (!isValid) {
      wx.showToast({ title: errorMsg, icon: 'none' })
      return
    }
    
    wx.showLoading({ title: '保存中...' })
    
    try {
      const triggerData = {
        capsule_id: capsuleId,
        trigger_type: selectedType,
        ...config
      }
      
      if (config.target_date && config.target_time) {
        const dateStr = config.target_date
        const timeStr = config.target_time
        triggerData.target_date = new Date(`${dateStr}T${timeStr}:00`).toISOString()
      } else if (config.target_date) {
        triggerData.target_date = new Date(`${config.target_date}T00:00:00`).toISOString()
      }
      
      if (config.weather_time_start) {
        const [h, m] = config.weather_time_start.split(':')
        triggerData.weather_time_start = parseInt(h)
      }
      
      if (config.weather_time_end) {
        const [h, m] = config.weather_time_end.split(':')
        triggerData.weather_time_end = parseInt(h)
      }
      
      await app.request({
        url: '/triggers',
        method: 'POST',
        data: triggerData
      })
      
      wx.hideLoading()
      wx.showToast({ title: '保存成功', icon: 'success' })
      
      setTimeout(() => {
        wx.navigateBack()
      }, 1500)
      
    } catch (err) {
      wx.hideLoading()
      wx.showToast({ title: '保存失败，请重试', icon: 'none' })
    }
  },

  resetConfig() {
    this.setData({
      selectedType: '',
      config: {}
    })
  }
})
