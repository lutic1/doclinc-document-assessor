#!/usr/bin/env python3
"""
Comprehensive test runner for the complete Docling system
Runs both backend API tests and frontend integration tests
"""

import os
import sys
import subprocess
import time
import threading
import webbrowser
from pathlib import Path
import signal

def print_header(text):
    print(f"\n{'='*80}")
    print(f"  {text}")
    print(f"{'='*80}\n")

def print_step(text):
    print(f"🔹 {text}")

def check_dependencies():
    """Check if test dependencies are available"""
    print_step("Checking test dependencies...")
    
    required_packages = ['pytest', 'httpx', 'fastapi']
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
            print(f"  ✓ {package}")
        except ImportError:
            missing_packages.append(package)
            print(f"  ❌ {package}")
    
    if missing_packages:
        print(f"\nInstalling missing packages: {', '.join(missing_packages)}")
        try:
            subprocess.run([
                sys.executable, "-m", "pip", "install"
            ] + missing_packages, check=True)
            print("✓ Test dependencies installed")
        except subprocess.CalledProcessError:
            print("❌ Failed to install test dependencies")
            return False
    else:
        print("✓ All test dependencies available")
    
    return True

def run_backend_tests():
    """Run backend API tests"""
    print_header("BACKEND TESTS")
    
    backend_test_file = Path("Backend/test_backend.py")
    if not backend_test_file.exists():
        print("❌ Backend test file not found")
        return False, 0, 0
    
    print_step("Running backend API tests...")
    
    try:
        # Change to backend directory and run tests
        result = subprocess.run([
            sys.executable, "test_backend.py"
        ], cwd="Backend", capture_output=True, text=True, timeout=300)
        
        print("Backend Test Output:")
        print("-" * 40)
        print(result.stdout)
        if result.stderr:
            print("Errors:")
            print(result.stderr)
        print("-" * 40)
        
        # Parse results from output (basic parsing)
        output = result.stdout
        passed = output.count('✓')
        failed = output.count('❌')
        
        success = result.returncode == 0
        print(f"Backend Tests: {'PASSED' if success else 'FAILED'}")
        
        return success, passed, failed
        
    except subprocess.TimeoutExpired:
        print("❌ Backend tests timed out after 5 minutes")
        return False, 0, 1
    except Exception as e:
        print(f"❌ Error running backend tests: {e}")
        return False, 0, 1

def start_test_server():
    """Start the test server in background"""
    print_step("Starting test server for integration tests...")
    
    try:
        # Start test server
        proc = subprocess.Popen([
            sys.executable, "test_server.py"
        ], cwd="Backend", stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # Give server time to start
        time.sleep(3)
        
        # Check if server is running by trying to connect
        import urllib.request
        try:
            response = urllib.request.urlopen("http://localhost:8000", timeout=5)
            if response.getcode() == 200:
                print("✓ Test server started successfully")
                return proc
        except Exception:
            pass
        
        # If direct connection failed, server might still be starting
        print("⚠ Test server may still be starting...")
        return proc
        
    except Exception as e:
        print(f"❌ Failed to start test server: {e}")
        return None

def run_frontend_tests():
    """Run frontend tests by opening browser"""
    print_header("FRONTEND TESTS")
    
    frontend_test_file = Path("Frontend/test_frontend.html")
    if not frontend_test_file.exists():
        print("❌ Frontend test file not found")
        return False
    
    print_step("Opening frontend test suite in browser...")
    
    try:
        # Try to open the test file
        test_url = f"file://{frontend_test_file.absolute()}"
        print(f"Opening: {test_url}")
        
        # Open in default browser
        webbrowser.open(test_url)
        
        print("""
Frontend Test Instructions:
1. A browser window should have opened with the test suite
2. Click 'Run All Tests' to execute all frontend tests  
3. Review the results in the browser
4. Unit tests will run automatically
5. Integration tests require the backend server to be running

The browser will show:
- ✓ Passed tests in green
- ❌ Failed tests in red  
- ⚠️ Skipped tests in yellow
- A summary with pass/fail counts
        """)
        
        return True
        
    except Exception as e:
        print(f"❌ Failed to open frontend tests: {e}")
        return False

def run_integration_tests(server_proc):
    """Run integration tests with server"""
    print_header("INTEGRATION TESTS")
    
    if not server_proc:
        print("❌ Cannot run integration tests - server not running")
        return False, 0, 1
    
    print_step("Running integration tests against live server...")
    
    # Simple integration test
    try:
        import urllib.request
        import json
        
        print("Testing server endpoints...")
        
        # Test 1: Server health
        try:
            response = urllib.request.urlopen("http://localhost:8000", timeout=10)
            print("✓ Server health check passed")
            integration_passed = 1
        except Exception as e:
            print(f"❌ Server health check failed: {e}")
            integration_passed = 0
        
        # Test 2: API endpoints exist
        try:
            # This should return 404 but means endpoint routing works
            urllib.request.urlopen("http://localhost:8000/api/status/test")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                print("✓ API routing working (404 as expected)")
                integration_passed += 1
            else:
                print(f"⚠ API returned unexpected status: {e.code}")
        except Exception as e:
            print(f"❌ API test failed: {e}")
        
        total_tests = 2
        print(f"\nIntegration Tests: {integration_passed}/{total_tests} passed")
        
        return integration_passed == total_tests, integration_passed, total_tests - integration_passed
        
    except ImportError:
        print("❌ Cannot run integration tests - missing dependencies")
        return False, 0, 1

def cleanup_processes(processes):
    """Clean up any background processes"""
    print_step("Cleaning up background processes...")
    
    for proc in processes:
        if proc and proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=5)
                print("✓ Process terminated cleanly")
            except:
                try:
                    proc.kill()
                    print("⚠ Process force-killed")
                except:
                    print("❌ Could not terminate process")

def main():
    """Main test runner"""
    print_header("COMPREHENSIVE DOCLING SYSTEM TEST SUITE")
    
    # Track background processes
    background_processes = []
    
    try:
        # Check dependencies
        if not check_dependencies():
            print("❌ Dependency check failed")
            return 1
        
        total_passed = 0
        total_failed = 0
        
        # 1. Run Backend Tests
        backend_success, backend_passed, backend_failed = run_backend_tests()
        total_passed += backend_passed
        total_failed += backend_failed
        
        # 2. Start test server for integration tests
        server_proc = start_test_server()
        if server_proc:
            background_processes.append(server_proc)
        
        # 3. Run integration tests
        integration_success, integration_passed, integration_failed = run_integration_tests(server_proc)
        total_passed += integration_passed
        total_failed += integration_failed
        
        # 4. Run frontend tests (opens browser)
        frontend_success = run_frontend_tests()
        
        # Final Results
        print_header("FINAL TEST RESULTS")
        
        print(f"📊 Backend Tests: {'✓ PASSED' if backend_success else '❌ FAILED'}")
        print(f"📊 Integration Tests: {'✓ PASSED' if integration_success else '❌ FAILED'}")
        print(f"📊 Frontend Tests: {'✓ OPENED' if frontend_success else '❌ FAILED'}")
        
        print(f"\n📈 Overall Statistics:")
        print(f"   ✓ Tests Passed: {total_passed}")
        print(f"   ❌ Tests Failed: {total_failed}")
        if total_passed + total_failed > 0:
            success_rate = (total_passed / (total_passed + total_failed)) * 100
            print(f"   📊 Success Rate: {success_rate:.1f}%")
        
        print(f"\n🌐 Frontend tests are running in your browser")
        print(f"   Review the results there for complete frontend testing")
        
        # Keep server running for manual testing
        if server_proc and server_proc.poll() is None:
            print(f"\n🚀 Test server is still running at: http://localhost:8000")
            print(f"   You can test the complete system manually")
            print(f"   Press Ctrl+C to stop the server and exit")
            
            try:
                # Keep the script alive while server runs
                server_proc.wait()
            except KeyboardInterrupt:
                print(f"\n🛑 Stopping test server...")
        
        return 0 if backend_success and integration_success else 1
        
    except KeyboardInterrupt:
        print(f"\n🛑 Test execution interrupted by user")
        return 1
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        return 1
    finally:
        # Clean up
        cleanup_processes(background_processes)

if __name__ == "__main__":
    sys.exit(main())