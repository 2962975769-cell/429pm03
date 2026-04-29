const app = getApp()

Page({
  data: {
    capsuleId: null,
    capsule: {},
    mediaList: [],
    triggers: [],
    loading: true,
    isOwner: false,
    playingIndex: -1,
    audioProgress: 0,
    currentTime: 0,
    audioContext: null
  },

  onLoad(options) {
    if (options.id) {
      this.setData({ capsuleId: parseInt(options.id) })
      this.loadCapsuleDetail(parseInt(options.id))
    }
  },

  onUnload() {
    if (this.data.audioContext) {
      this.data.audioContext.stop()
      this.data.audioContext.destroy()
    }
  },

  async loadCapsuleDetail(id) {
    this.setData({ loading: true })
    
    try {
      const capsule = await app.request({
        url: `/capsules/${id}`,
        method: 'GET'
      })
      
      const userInfo = app.globalData.userInfo
      const isOwner = userInfo && capsule.owner_id === userInfo.id
      
      this.setData({
        capsule,
        mediaList: capsule.media || [],
        triggers: capsule.trigger_conditions || [],
        isOwner,
        loading: false
      })
      
    } catch (err) {
      console.error('加载胶囊详情失败:', err)
      this.setData({ 
        capsule: {},
        loading: false 
      })
    }
  },

  previewImage(e) {
    const url = e.currentTarget.dataset.url
    wx.previewImage({
      current: url,
      urls: this.data.mediaList
        .filter(m => m.media_type === 'image')
        .map(m => m.file_path)
    })
  },

  playAudio(e) {
    const index = e.currentTarget.dataset.index
    const media = this.data.mediaList[index]
    
    if (!media || !media.file_path) return
    
    const { playingIndex, audioContext } = this.data
    
    if (playingIndex === index) {
      if (audioContext) {
        audioContext.pause()
      }
      this.setData({ playingIndex: -1 })
      return
    }
    
    if (audioContext) {
      audioContext.stop()
      audioContext.destroy()
    }
    
    const newAudioContext = wx.createInnerAudioContext()
    newAudioContext.src = media.file_path
    
    newAudioContext.onPlay(() => {
      this.setData({ playingIndex: index })
    })
    
    newAudioContext.onTimeUpdate(() => {
      const progress = (newAudioContext.currentTime / newAudioContext.duration) * 100
      this.setData({
        audioProgress: progress,
        currentTime: Math.floor(newAudioContext.currentTime)
      })
    })
    
    newAudioContext.onEnded(() => {
      this.setData({ 
        playingIndex: -1,
        audioProgress: 0,
        currentTime: 0
      })
    })
    
    newAudioContext.onError((err) => {
      console.error('音频播放错误:', err)
      wx.showToast({ title: '音频播放失败', icon: 'none' })
      this.setData({ playingIndex: -1 })
    })
    
    newAudioContext.play()
    
    this.setData({ 
      audioContext: newAudioContext,
      playingIndex: index,
      audioProgress: 0,
      currentTime: 0
    })
  },

  getTriggerTypeName(type) {
    const names = {
      date: '指定日期',
      location: 'GPS地点',
      weather: '天气条件',
      steps: '步数触发',
      combined: '组合条件',
      none: '即时解锁'
    }
    return names[type] || type
  },

  getWeatherName(condition) {
    const names = {
      sunny: '晴天',
      cloudy: '多云',
      rainy: '雨天',
      snowy: '雪天',
      windy: '大风',
      foggy: '雾霾'
    }
    return names[condition] || condition
  },

  editCapsule() {
    wx.showToast({ 
      title: '编辑功能开发中', 
      icon: 'none' 
    })
  },

  deleteCapsule() {
    const that = this
    wx.showModal({
      title: '确认删除',
      content: '删除后无法恢复，确定要删除这份记忆吗？',
      confirmText: '删除',
      confirmColor: '#ff4757',
      async success(res) {
        if (res.confirm) {
          try {
            await app.request({
              url: `/capsules/${that.data.capsuleId}`,
              method: 'DELETE'
            })
            
            wx.showToast({ title: '已删除', icon: 'success' })
            
            setTimeout(() => {
              wx.navigateBack()
            }, 1500)
            
          } catch (err) {
            wx.showToast({ title: '删除失败', icon: 'none' })
          }
        }
      }
    })
  },

  formatDate(dateStr) {
    return app.formatDate(dateStr)
  },

  formatDateTime(dateStr) {
    return app.formatDateTime(dateStr)
  }
})
