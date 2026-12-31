// Telemedicine Video Consultation & WebRTC Jitsi Engine

function initJitsiMeet(roomName, userName, containerId) {
  const domain = "meet.jit.si";
  const options = {
    roomName: roomName,
    width: "100%",
    height: 550,
    parentNode: document.querySelector('#' + containerId),
    userInfo: {
      displayName: userName
    },
    configOverwrite: {
      startWithAudioMuted: false,
      startWithVideoMuted: false,
      disableThirdPartyRequests: true
    },
    interfaceConfigOverwrite: {
      TOOLBAR_BUTTONS: [
        'microphone', 'camera', 'closedcaptions', 'desktop', 'embedmeeting',
        'fullscreen', 'fittoscreen', 'chat', 'raisehand',
        'videoquality', 'filmstrip', 'tileview'
      ]
    }
  };

  try {
    const api = new JitsiMeetExternalAPI(domain, options);
    console.log('Jitsi Meet Consultation Session Initialized for:', roomName);
    
    api.addEventListeners({
      readyToClose: function() {
        alert('Consultation call ended.');
      }
    });
  } catch (e) {
    console.error('Failed to load Jitsi API embed:', e);
  }
}
