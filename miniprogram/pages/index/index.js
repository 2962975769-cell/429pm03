const app = getApp()

Page({
  data: {
    greeting: '',
    today: '',
    activeTab: 'sent',
    currentFilter: 'all',
    capsules: [],
    loading: true,
    stats: {
      total: 0,
      sealed: 0,
      unlocked: 0
    }
  },

  onLoad() {
    this.initPage()
  },

  onShow() {
    this.loadCapsules()
  },

  onPullDownRefresh() {
    this.loadCapsules().then(() => {
      wx.stopPullDownRefresh()
    })
  },

  initPage() {
    this.setGreeting()
    this.setToday()
    this.loadCapsules()
  },

  setGreeting() {
    const hour = new Date().getHours()
    let greeting = ''
    
    if (hour < 6) {
      greeting = '夜深了'
    } else if (hour < 9) {
      greeting = '早上好'
    } else if (hour < 12) {
      greeting = '上午好'
    } else if (hour < 14) {
      greeting = '中午好'
    } else if (hour < 17) {
      greeting = '下午好'
    } else if (hour < 19) {
      greeting = '傍晚好'
    } else {
      greeting = '晚上好'
    }
    
    this.setData({ greeting })
  },

  setToday() {
    const today = app.formatDate(new Date())
    this.setData({ today })
  },

  async loadCapsules() {
    this.setData({ loading: true })
    
    try {
      const params = {}
      
      if (this.data.currentFilter !== 'all') {
        params.status = this.data.currentFilter
      }
      
      const queryString = Object.keys(params)
        .map(key => `${key}=${params[key]}`)
        .join('&')
      
      const url = queryString ? `/capsules?${queryString}` : '/capsules'
      
      const result = await app.request({
        url: url,
        method: 'GET'
      })
      
      const filtered = this.filterByTab(result)
      
      const stats = this.calculateStats(result)
      
      this.setData({
        capsules: filtered,
        stats,
        loading: false
      })
    } catch (err) {
      console.error('加载胶囊列表失败:', err)
      this.setData({ 
        capsules: [],
        loading: false 
      })
    }
  },

  filterByTab(capsules) {
    const userInfo = app.globalData.userInfo
    if (!userInfo) return []
    
    return capsules.filter(capsule => {
      if (this.data.activeTab === 'sent') {
        return capsule.owner_id === userInfo.id
      } else {
        return capsule.recipient_id === userInfo.id
      }
    })
  },

  calculateStats(capsules) {
    const stats = {
      total: capsules.length,
      sealed: 0,
      unlocked: 0
    }
    
    capsules.forEach(capsule => {
      if (capsule.status === 'sealed') {
        stats.sealed++
      } else if (capsule.status === 'unlocked') {
        stats.unlocked++
      }
    })
    
    return stats
  },

  switchTab(e) {
    const tab = e.currentTarget.dataset.tab
    if (tab === this.data.activeTab) return
    
    this.setData({ activeTab: tab }, () => {
      this.loadCapsules()
    })
  },

  filterCapsules(e) {
    const filter = e.currentTarget.dataset.filter
    if (filter === this.data.currentFilter) return
    
    this.setData({ currentFilter: filter }, () => {
      this.loadCapsules()
    })
  },

  viewCapsule(e) {
    const id = e.currentTarget.dataset.id
    wx.navigateTo({
      url: `/pages/capsule/capsule?id=${id}`
    })
  },

  goToCreate() {
    wx.switchTab({
      url: '/pages/create/create'
    })
  },

  formatDate(dateStr) {
    return app.formatDate(dateStr)
  }
})
