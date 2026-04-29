const app = getApp()

Page({
  data: {
    formData: {
      title: '',
      description: '',
      recipient_name: ''
    },
    recipientOptions: ['给自己', '给特定的人'],
    recipientIndex: 0,
    showCustomRecipient: false,
    mediaList: [],
    selectedTrigger: 'none',
    triggerConfig: {},
    today: '',
    showActionSheet: false,
    weatherOptions: [
      { value: 'sunny', label: '晴天', icon: '☀️' },
      { value: 'cloudy', label: '多云', icon: '⛅' },
      { value: 'rainy', label: '雨天', icon: '🌧️' },
      { value: 'snowy', label: '雪天', icon: '❄️' },
      { value: 'windy', label: '大风', icon: '💨' },
      { value: 'foggy', label: '雾霾', icon: '🌫️' }
    ]
  },

  onLoad() {
    const today = app.formatDate(new Date())
    this.setData({ today })
  },

  onInput(e) {
    const field = e.currentTarget.dataset.field
    const value = e.detail.value
    
    this.setData({
      [`formData.${field}`]: value
    })
  },

  onRecipientChange(e) {
    const index = parseInt(e.detail.value)
    this.setData({
      recipientIndex: index,
      showCustomRecipient: index === 1
    })
  },

  selectTrigger(e) {
    const type = e.currentTarget.dataset.type
    this.setData({
      selectedTrigger: type,
      triggerConfig: {}
    })
  },

  onDateChange(e) {
    this.setData({
      'triggerConfig.target_date': e.detail.value
    })
  },

  onTimeChange(e) {
    this.setData({
      'triggerConfig.target_time': e.detail.value
    })
  },

  chooseLocation() {
    const that = this
    wx.chooseLocation({
      success(res) {
        that.setData({
          'triggerConfig.location_lat': res.latitude,
          'triggerConfig.location_lng': res.longitude,
          'triggerConfig.location_name': res.name,
          'triggerConfig.location_radius': 100
        })
      },
      fail(err) {
        if (err.errMsg.includes('auth deny')) {
          wx.showModal({
            title: '需要位置权限',
            content: '请在设置中开启位置权限，以便使用地点触发功能',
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
      'triggerConfig.location_radius': e.detail.value
    })
  },

  selectWeather(e) {
    const value = e.currentTarget.dataset.value
    this.setData({
      'triggerConfig.weather_condition': value
    })
  },

  onWeatherTimeStartChange(e) {
    this.setData({
      'triggerConfig.weather_time_start': e.detail.value
    })
  },

  onWeatherTimeEndChange(e) {
    this.setData({
      'triggerConfig.weather_time_end': e.detail.value
    })
  },

  onStepsChange(e) {
    const value = parseInt(e.detail.value) || 0
    this.setData({
      'triggerConfig.steps_threshold': value
    })
  },

  showAddMedia() {
    this.setData({ showActionSheet: true })
  },

  hideActionSheet() {
    this.setData({ showActionSheet: false })
  },

  addImage() {
    const that = this
    this.hideActionSheet()
    
    wx.chooseMedia({
      count: 9 - that.data.mediaList.length,
      mediaType: ['image'],
      sourceType: ['album', 'camera'],
      success(res) {
        const tempFiles = res.tempFiles
        tempFiles.forEach(file => {
          that.uploadMedia(file.tempFilePath, 'image', file.size)
        })
      }
    })
  },

  startRecord() {
    const that = this
    this.hideActionSheet()
    
    wx.getRecorderManager().onStop((res) => {
      that.uploadMedia(res.tempFilePath, 'audio', res.duration)
    })
    
    wx.showModal({
      title: '录制语音',
      content: '点击确定开始录制，再次点击停止',
      success(res) {
        if (res.confirm) {
          wx.getRecorderManager().start({
            format: 'mp3'
          })
          wx.showToast({
            title: '录音中...',
            icon: 'none',
            duration: 60000
          })
          
          setTimeout(() => {
            wx.getRecorderManager().stop()
            wx.hideToast()
          }, 60000)
        }
      }
    })
  },

  addText() {
    const that = this
    this.hideActionSheet()
    
    wx.showModal({
      title: '添加文字',
      editable: true,
      placeholderText: '输入文字内容...',
      success(res) {
        if (res.confirm && res.content) {
          that.data.mediaList.push({
            id: Date.now(),
            media_type: 'text',
            content: res.content
          })
          that.setData({
            mediaList: that.data.mediaList
          })
        }
      }
    })
  },

  async uploadMedia(filePath, mediaType, sizeOrDuration) {
    wx.showLoading({ title: '上传中...' })
    
    try {
      const formData = {
        capsule_id: 0,
        sort_order: this.data.mediaList.length
      }
      
      const result = await app.uploadFile({
        url: '/media/upload',
        filePath: filePath,
        name: 'file',
        formData: formData
      })
      
      this.data.mediaList.push({
        id: result.id || Date.now(),
        media_type: mediaType,
        file_path: filePath,
        file_name: result.file_name || '上传的文件',
        file_size: mediaType === 'image' ? sizeOrDuration : undefined,
        duration: mediaType === 'audio' ? Math.floor(sizeOrDuration / 1000) : undefined
      })
      
      this.setData({
        mediaList: this.data.mediaList
      })
      
      wx.hideLoading()
      wx.showToast({ title: '上传成功', icon: 'success' })
    } catch (err) {
      wx.hideLoading()
      wx.showToast({ title: '上传失败', icon: 'none' })
    }
  },

  removeMedia(e) {
    const index = e.currentTarget.dataset.index
    this.data.mediaList.splice(index, 1)
    this.setData({
      mediaList: this.data.mediaList
    })
  },

  async submitCapsule() {
    const { formData, selectedTrigger, triggerConfig, mediaList, recipientIndex } = this.data
    
    if (!formData.title.trim()) {
      wx.showToast({ title: '请输入胶囊标题', icon: 'none' })
      return
    }
    
    wx.showLoading({ title: '封存中...' })
    
    try {
      const capsuleData = {
        title: formData.title.trim(),
        description: formData.description.trim() || undefined,
        recipient_name: recipientIndex === 1 ? formData.recipient_name : undefined
      }
      
      const capsule = await app.request({
        url: '/capsules',
        method: 'POST',
        data: capsuleData
      })
      
      if (selectedTrigger !== 'none') {
        const triggerData = {
          capsule_id: capsule.id,
          trigger_type: selectedTrigger,
          ...triggerConfig
        }
        
        if (triggerConfig.target_date && triggerConfig.target_time) {
          const dateStr = triggerConfig.target_date
          const timeStr = triggerConfig.target_time
          triggerData.target_date = new Date(`${dateStr}T${timeStr}:00`).toISOString()
        } else if (triggerConfig.target_date) {
          triggerData.target_date = new Date(`${triggerConfig.target_date}T00:00:00`).toISOString()
        }
        
        if (triggerConfig.weather_time_start) {
          const [h, m] = triggerConfig.weather_time_start.split(':')
          triggerData.weather_time_start = parseInt(h) * 60 + parseInt(m)
        }
        
        if (triggerConfig.weather_time_end) {
          const [h, m] = triggerConfig.weather_time_end.split(':')
          triggerData.weather_time_end = parseInt(h) * 60 + parseInt(m)
        }
        
        await app.request({
          url: '/triggers',
          method: 'POST',
          data: triggerData
        })
      }
      
      for (let i = 0; i < mediaList.length; i++) {
        const media = mediaList[i]
        if (media.media_type === 'text') {
          await app.request({
            url: '/media/text',
            method: 'POST',
            data: {
              capsule_id: capsule.id,
              content: media.content,
              sort_order: i
            }
          })
        }
      }
      
      wx.hideLoading()
      wx.showModal({
        title: '封存成功 ✨',
        content: '这份记忆已被妥善保存，等待在未来的某个时刻与你重逢',
        showCancel: false,
        success() {
          wx.switchTab({
            url: '/pages/index/index'
          })
        }
      })
      
    } catch (err) {
      wx.hideLoading()
      wx.showToast({ title: '封存失败，请重试', icon: 'none' })
    }
  },

  resetForm() {
    this.setData({
      formData: {
        title: '',
        description: '',
        recipient_name: ''
      },
      recipientIndex: 0,
      showCustomRecipient: false,
      mediaList: [],
      selectedTrigger: 'none',
      triggerConfig: {}
    })
  }
})
