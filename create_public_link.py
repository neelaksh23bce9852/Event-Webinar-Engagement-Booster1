from pyngrok import ngrok
import requests
import time

def create_public_tunnel():
    """Create a public tunnel to the Flask server"""
    print("🌐 Creating public tunnel for your event engagement system...")
    
    try:
        # Create tunnel to local Flask server
        public_tunnel = ngrok.connect(5000)
        public_url = public_tunnel.public_url
        
        print(f"\n✅ SUCCESS! Your event engagement system is now publicly accessible:")
        print(f"🔗 Public URL: {public_url}")
        print(f"📊 Dashboard: {public_url}/dashboard")
        print(f"\n📱 Share these links to access from any device:")
        print(f"   • Main page: {public_url}")
        print(f"   • Dashboard: {public_url}/dashboard")
        
        print(f"\n🏠 Local network access (same WiFi):")
        print(f"   • http://10.148.115.137:5000")
        print(f"   • http://10.148.115.137:5000/dashboard")
        
        print(f"\n⚠️  Important:")
        print(f"   • Keep this script running to maintain the public link")
        print(f"   • The link will expire when you stop this script")
        print(f"   • Make sure your Flask server is running on port 5000")
        
        # Test if the tunnel is working
        try:
            response = requests.get(f"{public_url}/", timeout=10)
            if response.status_code == 200:
                print(f"\n✅ Tunnel is working! Status: {response.status_code}")
            else:
                print(f"\n⚠️  Tunnel created but server returned: {response.status_code}")
        except Exception as e:
            print(f"\n⚠️  Tunnel created but couldn't test connection: {e}")
        
        print(f"\n🔄 Keeping tunnel alive... Press Ctrl+C to stop")
        
        # Keep the tunnel alive
        try:
            while True:
                time.sleep(30)  # Check every 30 seconds
                tunnels = ngrok.get_tunnels()
                if not tunnels:
                    print("🔄 Tunnel disconnected. Reconnecting...")
                    public_tunnel = ngrok.connect(5000)
                    public_url = public_tunnel.public_url
                    print(f"🔗 New public URL: {public_url}")
                
        except KeyboardInterrupt:
            print("\n\n🛑 Stopping public tunnel...")
            ngrok.disconnect(public_tunnel.public_url)
            ngrok.kill()
            print("✅ Tunnel stopped successfully!")
            
    except Exception as e:
        print(f"\n❌ Error creating tunnel: {e}")
        print(f"\n💡 Alternative options:")
        print(f"   • Use local network: http://10.148.115.137:5000")
        print(f"   • Set up port forwarding on your router")
        print(f"   • Use other tunnel services like CloudFlare Tunnel")

if __name__ == "__main__":
    create_public_tunnel()