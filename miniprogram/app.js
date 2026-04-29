App({
  globalData: {
    userInfo: null,
    token: null,
    baseUrl: 'http://localhost:8000/api/v1'
  },

  onLaunch() {
    this.checkLoginStatus()
    this.startLocationMonitor()
  },

  checkLoginStatus() {
    const token = wx.getStorageSync('token')
    const userInfo = wx.getStorageSync('userInfo')
    
    if (token && userInfo) {
      this.globalData.token = token
      this.globalData.userInfo = userInfo
    } else {
      this.wechatLogin()
    }
  },

  wechatLogin() {
    return new Promise((resolve, reject) => {
      wx.login({
        success: async (res) => {
          if (res.code) {
            try {
              const result = await this.request({
                url: '/auth/login',
                method: 'POST',
                data: { code: res.code },
                skipAuth: true
              })
              
              const token = result.access_token
              wx.setStorageSync('token', token)
              this.globalData.token = token
              
              const userInfo = await this.request({
                url: '/users/me',
                method: 'GET'
              })
              
              this.globalData.userInfo = userInfo
              wx.setStorageSync('userInfo', userInfo)
              
              resolve(userInfo)
            } catch (err) {
              reject(err)
            }
          } else {
            reject(new Error('微信登录失败'))
          }
        },
        fail: reject
      })
    })
  },

  request(options) {
    return new Promise((resolve, reject) => {
      const { url, method = 'GET', data, skipAuth = false } = options
      
      const header = {
        'Content-Type': 'application/json'
      }
      
      if (!skipAuth && this.globalData.token) {
        header['Authorization'] = `Bearer ${this.globalData.token}`
      }
      
      wx.request({
        url: this.globalData.baseUrl + url,
        method,
        data,
        header,
        success: (res) => {
          if (res.statusCode >= 200 && res.statusCode < 300) {
            resolve(res.data)
          } else if (res.statusCode === 401) {
            wx.removeStorageSync('token')
            wx.removeStorageSync('userInfo')
            this.globalData.token = null
            this.globalData.userInfo = null
            
            wx.showModal({
              title: '登录已过期',
              content: '请重新登录',
              showCancel: false,
              success: () => {
                this.wechatLogin()
              }
            })
            reject(new Error('未授权'))
          } else {
            const errMsg = res.data?.detail || '请求失败'
            wx.showToast({
              title: errMsg,
              icon: 'none'
            })
            reject(new Error(errMsg))
          }
        },
        fail: (err) => {
          wx.showToast({
            title: '网络错误',
            icon: 'none'
          })
          reject(err)
        }
      })
    })
  },

  uploadFile(options) {
    return new Promise((resolve, reject) => {
      const { url, filePath, name = 'file', formData } = options
      
      const header = {}
      if (this.globalData.token) {
        header['Authorization'] = `Bearer ${this.globalData.token}`
      }
      
      wx.uploadFile({
        url: this.globalData.baseUrl + url,
        filePath,
        name,
        formData,
        header,
        success: (res) => {
          if (res.statusCode >= 200 && res.statusCode < 300) {
            try {
              const data = JSON.parse(res.data)
              resolve(data)
            } catch (e) {
              resolve(res.data)
            }
          } else {
            reject(new Error('上传失败'))
          }
        },
        fail: reject
      })
    })
  },

  startLocationMonitor() {
    const that = this
    
    wx.onLocationChange((location) => {
      that.checkTriggers(location.latitude, location.longitude)
    })
    
    wx.startLocationUpdate({
      success: () => {
        console.log('位置更新已启动')
      },
      fail: (err) => {
        console.log('位置更新启动失败:', err)
      }
    })
  },

  async checkTriggers(lat, lng) {
    try {
      const result = await this.request({
        url: '/triggers/check',
        method: 'POST',
        data: {
          lat,
          lng
        }
      })
      
      if (result.unlocked_capsules && result.unlocked_capsules.length > 0) {
        result.unlocked_capsules.forEach(capsule => {
          this.showUnlockNotification(capsule)
        })
      }
    } catch (err) {
      console.log('检查触发条件失败:', err)
    }
  },

  showUnlockNotification(capsule) {
    const triggerMessages = {
      date: '时光流逝，约定的日子到了',
      location: '你来到了约定的地点',
      weather: '天气正好，适合打开这份记忆',
      steps: '走过的路，让这份记忆苏醒'
    }
    
    const message = triggerMessages[capsule.trigger_type] || '有一份记忆等待你打开'
    
    wx.showModal({
      title: '🎁 意外的礼物',
      content: `${message}\n「${capsule.title}」已解锁`,
      confirmText: '查看',
      cancelText: '稍后',
      success: (res) => {
        if (res.confirm) {
          wx.navigateTo({
            url: `/pages/capsule/capsule?id=${capsule.capsule_id}`
          })
        }
      }
    })
  },

  formatDate(date) {
    const d = new Date(date)
    const year = d.getFullYear()
    const month = String(d.getMonth() + 1).padStart(2, '0')
    const day = String(d.getDate()).padStart(2, '0')
    return `${year}-${month}-${day}`
  },

  formatDateTime(date) {
    const d = new Date(date)
    const year = d.getFullYear()
    const month = String(d.getMonth() + 1).padStart(2, '0')
    const day = String(d.getDate()).padStart(2, '0')
    const hour = String(d.getHours()).padStart(2, '0')
    const minute = String(d.getMinutes()).padStart(2, '0')
    return `${year}-${month}-${day} ${hour}:${minute}`
  }
})
