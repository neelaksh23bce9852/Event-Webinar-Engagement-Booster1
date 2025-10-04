import subprocess
import time
import sys
import requests

def create_ngrok_tunnel():
    """Create a public tunnel using ngrok"""
    print("🌐 Creating public tunnel for your event engagement system...")
    print("⏳ Please wait while we establish the connection...")
    
    try:
        # Start ngrok tunnel
        print("🔄 Starting ngrok tunnel...")
        process = subprocess.Popen(
            ['ngrok', 'http', '5000', '--log=stdout'],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        # Wait a bit for ngrok to start
        time.sleep(5)
        
        # Get the public URL from ngrok API
        try:
            response = requests.get('http://127.0.0.1:4040/api/tunnels')
            if response.status_code == 200:
                tunnels = response.json()['tunnels']
                if tunnels:
                    public_url = tunnels[0]['public_url']
                    print(f"\n✅ SUCCESS! Your event engagement system is now PUBLIC:")
                    print(f"🔗 Public URL: {public_url}")
                    print(f"📊 Dashboard: {public_url}/dashboard")
                    print(f"\n📱 Share these links for global access:")
                    print(f"   • Main page: {public_url}")
                    print(f"   • Dashboard: {public_url}/dashboard")
                    print(f"\n🏠 Local network access (same WiFi):")
                    print(f"   • http://10.148.115.137:5000")
                    print(f"   • http://10.148.115.137:5000/dashboard")
                    print(f"\n⚠️  Important:")
                    print(f"   • This link works from anywhere on the internet")
                    print(f"   • Keep this script running to maintain the link")
                    print(f"   • Press Ctrl+C to stop the public tunnel")
                    
                    return public_url, process
                else:
                    print("❌ No tunnels found")
                    return None, process
            else:
                print(f"❌ Failed to get tunnel info: {response.status_code}")
                return None, process
                
        except Exception as e:
            print(f"❌ Error getting tunnel URL: {e}")
            return None, process
            
    except FileNotFoundError:
        print("❌ ngrok not found. Please install ngrok:")
        print("   1. Go to https://ngrok.com/download")
        print("   2. Download and install ngrok")
        print("   3. Run this script again")
        return None, None
    except Exception as e:
        print(f"❌ Error starting tunnel: {e}")
        return None, None

def main():
    print("🚀 Event Engagement System - Public Access Setup")
    print("=" * 50)
    
    # Check if Flask server is running
    try:
        response = requests.get('http://127.0.0.1:5000', timeout=5)
        print("✅ Flask server is running!")
    except:
        print("❌ Flask server not running. Please start it first:")
        print("   python server.py")
        return
    
    # Create tunnel
    public_url, process = create_ngrok_tunnel()
    
    if public_url and process:
        try:
            print(f"\n🔄 Tunnel is active. Keeping it alive...")
            print(f"💡 Test the link: {public_url}")
            
            # Keep the tunnel alive
            while True:
                time.sleep(30)
                # Check if process is still running
                if process and process.poll() is not None:
                    print("🔄 Tunnel process stopped. Attempting restart...")
                    public_url, process = create_ngrok_tunnel()
                    if not public_url:
                        break
                        
        except KeyboardInterrupt:
            print("\n\n🛑 Stopping public tunnel...")
            if process:
                process.terminate()
            print("✅ Tunnel stopped!")
    else:
        print("\n💡 Alternative: Use local network access:")
        print("   http://10.148.115.137:5000")

if __name__ == "__main__":
    main()