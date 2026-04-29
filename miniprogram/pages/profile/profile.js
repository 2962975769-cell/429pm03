const app = getApp()

Page({
  data: {
    userInfo: {},
    stats: {
      sent: 0,
      received: 0,
      unlocked: 0
    }
  },

  onShow() {
    this.loadUserInfo()
    this.loadStats()
  },

  async loadUserInfo() {
    const userInfo = app.globalData.userInfo
    if (userInfo) {
      this.setData({ userInfo })
    }
  },

  async loadStats() {
    try {
      const result = await app.request({
        url: '/capsules',
        method: 'GET'
      })
      
      const userInfo = app.globalData.userInfo
      const userId = userInfo?.id
      
      let sent = 0
      let received = 0
      let unlocked = 0
      
      result.forEach(capsule => {
        if (capsule.owner_id === userId) {
          sent++
        }
        if (capsule.recipient_id === userId && capsule.status === 'sealed') {
          received++
        }
        if (capsule.status === 'unlocked') {
          if (capsule.owner_id === userId || capsule.recipient_id === userId) {
            unlocked++
          }
        }
      })
      
      this.setData({
        stats: { sent, received, unlocked }
      })
      
    } catch (err) {
      console.error('加载统计数据失败:', err)
    }
  },

  goToCapsules(e) {
    const filter = e.currentTarget.dataset.filter
    wx.switchTab({
      url: '/pages/index/index'
    })
  },

  async checkLocationTrigger() {
    const that = this
    
    wx.showLoading({ title: '检查中...' })
    
    try {
      const location = await new Promise((resolve, reject) => {
        wx.getLocation({
          type: 'wgs84',
          success: resolve,
          fail: reject
        })
      })
      
      const result = await app.request({
        url: '/triggers/check',
        method: 'POST',
        data: {
          lat: location.latitude,
          lng: location.longitude
        }
      })
      
      wx.hideLoading()
      
      if (result.unlocked_capsules && result.unlocked_capsules.length > 0) {
        result.unlocked_capsules.forEach(capsule => {
          app.showUnlockNotification(capsule)
        })
      } else {
        wx.showToast({
          title: '当前位置未触发任何胶囊',
          icon: 'none'
        })
      }
      
    } catch (err) {
      wx.hideLoading()
      
      if (err.errMsg && err.errMsg.includes('auth deny')) {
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
      } else {
        wx.showToast({
          title: '检查失败，请重试',
          icon: 'none'
        })
      }
    }
  },

  updateUserInfo() {
    const that = this
    
    wx.showActionSheet({
      itemList: ['修改昵称', '更换头像'],
      success(res) {
        if (res.tapIndex === 0) {
          that.editNickname()
        } else if (res.tapIndex === 1) {
          that.changeAvatar()
        }
      }
    })
  },

  editNickname() {
    const that = this
    
    wx.showModal({
      title: '修改昵称',
      editable: true,
      placeholderText: this.data.userInfo.nickname || '请输入昵称',
      async success(res) {
        if (res.confirm && res.content) {
          try {
            await app.request({
              url: '/users/me',
              method: 'PUT',
              data: { nickname: res.content }
            })
            
            app.globalData.userInfo.nickname = res.content
            wx.setStorageSync('userInfo', app.globalData.userInfo)
            
            that.setData({
              'userInfo.nickname': res.content
            })
            
            wx.showToast({ title: '修改成功', icon: 'success' })
          } catch (err) {
            wx.showToast({ title: '修改失败', icon: 'none' })
          }
        }
      }
    })
  },

  changeAvatar() {
    const that = this
    
    wx.chooseMedia({
      count: 1,
      mediaType: ['image'],
      sourceType: ['album', 'camera'],
      async success(res) {
        const tempFilePath = res.tempFiles[0].tempFilePath
        
        wx.showLoading({ title: '上传中...' })
        
        try {
          const uploadResult = await app.uploadFile({
            url: '/media/upload',
            filePath: tempFilePath,
            name: 'file',
            formData: { capsule_id: 0 }
          })
          
          await app.request({
            url: '/users/me',
            method: 'PUT',
            data: { avatar_url: uploadResult.file_path || tempFilePath }
          })
          
          app.globalData.userInfo.avatar_url = tempFilePath
          wx.setStorageSync('userInfo', app.globalData.userInfo)
          
          that.setData({
            'userInfo.avatar_url': tempFilePath
          })
          
          wx.hideLoading()
          wx.showToast({ title: '修改成功', icon: 'success' })
          
        } catch (err) {
          wx.hideLoading()
          wx.showToast({ title: '上传失败', icon: 'none' })
        }
      }
    })
  },

  showAbout() {
    wx.showModal({
      title: '关于回声胶囊',
      content: '回声胶囊 v1.0.0\n\n这不是一个普通的日记本，而是一个能与未来对话的时光机。\n\n用文字、语音甚至一张照片，为未来的自己或某个特定的人封存一段记忆。\n\n让每一次回忆的重逢都充满仪式感。',
      showCancel: false,
      confirmText: '知道了'
    })
  },

  feedback() {
    wx.showModal({
      title: '意见反馈',
      content: '感谢您使用回声胶囊！\n\n如有任何问题或建议，请通过以下方式联系我们：\n\n邮箱：feedback@echocapsule.com',
      showCancel: false,
      confirmText: '知道了'
    })
  }
})
