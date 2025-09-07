// Telegram WebApp API polyfill для разработки
if (typeof window !== 'undefined' && !window.Telegram) {
  window.Telegram = {
    WebApp: {
      ready: () => console.log('Telegram WebApp ready'),
      initData: 'user=%7B%22id%22%3A123456789%2C%22first_name%22%3A%22Test%22%2C%22last_name%22%3A%22User%22%2C%22username%22%3A%22testuser%22%2C%22language_code%22%3A%22ru%22%7D&chat_instance=-123456789&chat_type=sender&auth_date=1234567890&hash=test_hash',
      initDataUnsafe: {
        user: {
          id: 123456789,
          first_name: 'Test',
          last_name: 'User',
          username: 'testuser',
          language_code: 'ru'
        },
        auth_date: 1234567890,
        hash: 'test_hash'
      },
      version: '6.0',
      platform: 'web',
      colorScheme: 'light',
      themeParams: {
        bg_color: '#ffffff',
        text_color: '#000000',
        hint_color: '#999999',
        link_color: '#2481cc',
        button_color: '#2481cc',
        button_text_color: '#ffffff'
      },
      isExpanded: true,
      viewportHeight: 600,
      viewportStableHeight: 600,
      headerColor: '#ffffff',
      backgroundColor: '#ffffff',
      isClosingConfirmationEnabled: false,
      isVerticalSwipesEnabled: true,
      MainButton: {
        text: 'CONTINUE',
        color: '#2481cc',
        textColor: '#ffffff',
        isVisible: false,
        isActive: true,
        isProgressVisible: false,
        setText: (text) => console.log('MainButton setText:', text),
        onClick: (callback) => console.log('MainButton onClick:', callback),
        offClick: (callback) => console.log('MainButton offClick:', callback),
        show: () => console.log('MainButton show'),
        hide: () => console.log('MainButton hide'),
        enable: () => console.log('MainButton enable'),
        disable: () => console.log('MainButton disable'),
        showProgress: (leaveActive) => console.log('MainButton showProgress:', leaveActive),
        hideProgress: () => console.log('MainButton hideProgress'),
        setParams: (params) => console.log('MainButton setParams:', params)
      },
      BackButton: {
        isVisible: false,
        onClick: (callback) => console.log('BackButton onClick:', callback),
        offClick: (callback) => console.log('BackButton offClick:', callback),
        show: () => console.log('BackButton show'),
        hide: () => console.log('BackButton hide')
      },
      HapticFeedback: {
        impactOccurred: (style) => console.log('HapticFeedback impactOccurred:', style),
        notificationOccurred: (type) => console.log('HapticFeedback notificationOccurred:', type),
        selectionChanged: () => console.log('HapticFeedback selectionChanged')
      },
      showAlert: (message, callback) => {
        alert(message)
        if (callback) callback()
      },
      showConfirm: (message, callback) => {
        const result = confirm(message)
        if (callback) callback(result)
      },
      showPopup: (params, callback) => {
        console.log('showPopup:', params)
        if (callback) callback('ok')
      },
      close: () => console.log('WebApp close'),
      expand: () => console.log('WebApp expand'),
      sendData: (data) => console.log('WebApp sendData:', data),
      switchInlineQuery: (query, choose_chat_types) => console.log('WebApp switchInlineQuery:', query, choose_chat_types),
      openLink: (url, options) => {
        console.log('WebApp openLink:', url, options)
        window.open(url, '_blank')
      },
      openTelegramLink: (url) => {
        console.log('WebApp openTelegramLink:', url)
        window.open(url, '_blank')
      },
      openInvoice: (url, callback) => {
        console.log('WebApp openInvoice:', url)
        if (callback) callback('paid')
      },
      requestWriteAccess: (callback) => {
        console.log('WebApp requestWriteAccess')
        if (callback) callback(true)
      },
      requestContact: (callback) => {
        console.log('WebApp requestContact')
        if (callback) callback(true)
      }
    }
  }
}
