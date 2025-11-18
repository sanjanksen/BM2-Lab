import os
import unittest
import vtk, qt, ctk, slicer
from slicer.ScriptedLoadableModule import *
import logging
import socket
import json
import threading

#
# t3_Module
#

class t3_Module(ScriptedLoadableModule):
    def __init__(self, parent):
        ScriptedLoadableModule.__init__(self, parent)
        self.parent.title = "t3 Module"
        self.parent.categories = ["Examples"]
        self.parent.dependencies = []
        self.parent.contributors = ["Your Name"]
        self.parent.helpText = """
This module manages markup points via TCP commands.
Supports: add, move, list, delete, and clear operations.
"""
        self.parent.helpText += self.getDefaultModuleDocumentationLink()
        self.parent.acknowledgementText = """
This module was created as an example.
"""

#
# t3_ModuleWidget
#

class t3_ModuleWidget(ScriptedLoadableModuleWidget):
    def setup(self):
        ScriptedLoadableModuleWidget.setup(self)

        # Parameters Area
        parametersCollapsibleButton = ctk.ctkCollapsibleButton()
        parametersCollapsibleButton.text = "Parameters"
        self.layout.addWidget(parametersCollapsibleButton)

        parametersFormLayout = qt.QFormLayout(parametersCollapsibleButton)

        # Load Markup Button
        self.loadMarkupButton = qt.QPushButton("Add Markup Point")
        self.loadMarkupButton.toolTip = "Click to add a markup point to the scene"
        self.loadMarkupButton.enabled = True
        parametersFormLayout.addRow(self.loadMarkupButton)

        # Clear Markup Button
        self.clearMarkupButton = qt.QPushButton("Clear All Markup Points")
        self.clearMarkupButton.toolTip = "Click to remove all markup points from the scene"
        self.clearMarkupButton.enabled = True
        parametersFormLayout.addRow(self.clearMarkupButton)

        # Point count label
        self.pointCountLabel = qt.QLabel("Points: 0")
        parametersFormLayout.addRow(self.pointCountLabel)

        # connections
        self.loadMarkupButton.connect('clicked(bool)', self.onLoadMarkupButton)
        self.clearMarkupButton.connect('clicked(bool)', self.onClearMarkupButton)

        # Add vertical spacer
        self.layout.addStretch(1)

        # Get or create the singleton logic instance
        self.logic = t3_ModuleLogic.getInstance()
        
        # Start server listener only if not already running
        if not self.logic.is_listener_running():
            self.logic.start_listener()
        
        self.updatePointCount()

    def cleanup(self):
        # Stop the listener when the module is closed
        if hasattr(self, 'logic') and self.logic:
            self.logic.stop_listener()

    def updatePointCount(self):
        if hasattr(self, 'logic') and self.logic and self.logic.markupsNode:
            count = self.logic.markupsNode.GetNumberOfControlPoints()
            self.pointCountLabel.text = f"Points: {count}"
        else:
            self.pointCountLabel.text = "Points: 0"

    def onLoadMarkupButton(self):
        self.logic.add_markup_point(0, 0, 0)
        self.updatePointCount()
        print("Markup point added!")

    def onClearMarkupButton(self):
        self.logic.clear_all_points()
        self.updatePointCount()
        print("All markup points cleared!")

#
# t3_ModuleLogic
#

class t3_ModuleLogic(ScriptedLoadableModuleLogic):
    _instance = None
    
    @classmethod
    def getInstance(cls):
        """Singleton pattern to ensure only one logic instance exists"""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
    
    def __init__(self):
        if t3_ModuleLogic._instance is not None:
            # If instance already exists, don't reinitialize
            return
        ScriptedLoadableModuleLogic.__init__(self)
        self.markupsNode = None
        self.listener_thread = None
        self.listener_running = False
        self.server_socket = None
        self.initialize_markup_node()

    def initialize_markup_node(self):
        """Create or get the markup node for tracking points"""
        # Look for existing node using GetFirstNodeByName (returns None if not found)
        existingNode = slicer.mrmlScene.GetFirstNodeByName('MCPMarkupPoints')
        
        if existingNode:
            self.markupsNode = existingNode
            # IMPORTANT FIX: Clear any existing points when reusing the node
            # This prevents the "Point 1" at center issue when reloading the module
            self.markupsNode.RemoveAllControlPoints()
            logging.info("Found existing markup node and cleared all points")
        else:
            # Node doesn't exist, create a new one
            self.markupsNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsFiducialNode")
            self.markupsNode.SetName("MCPMarkupPoints")
            
            # Remove any automatically created control points
            # Some versions of Slicer may create a default point at (0,0,0)
            self.markupsNode.RemoveAllControlPoints()
            
            logging.info("Created new markup node with no default points")

    def add_markup_point(self, x, y, z, label=None):
        """Add a new markup point and return its index"""
        if not self.markupsNode or not slicer.mrmlScene.IsNodePresent(self.markupsNode):
            self.initialize_markup_node()
        
        pointIndex = self.markupsNode.AddControlPoint(vtk.vtkVector3d(x, y, z))
        
        if label:
            self.markupsNode.SetNthControlPointLabel(pointIndex, label)
        else:
            self.markupsNode.SetNthControlPointLabel(pointIndex, f"Point {pointIndex + 1}")
        
        print(f"Added point {pointIndex} at ({x}, {y}, {z})")
        return pointIndex

    def move_markup_point(self, pointIndex, x, y, z):
        """Move an existing markup point"""
        if self.markupsNode is not None and slicer.mrmlScene.IsNodePresent(self.markupsNode):
            if pointIndex < self.markupsNode.GetNumberOfControlPoints():
                self.markupsNode.SetNthControlPointPosition(pointIndex, x, y, z)
                print(f"Moved point {pointIndex} to ({x}, {y}, {z})")
                return True
            else:
                print(f"Point index {pointIndex} does not exist")
                return False
        else:
            print("No markup node to move or node no longer in scene")
            return False

    def list_points(self):
        """Return information about all current markup points"""
        if not self.markupsNode or not slicer.mrmlScene.IsNodePresent(self.markupsNode):
            return []
        
        points = []
        for i in range(self.markupsNode.GetNumberOfControlPoints()):
            pos = [0, 0, 0]
            self.markupsNode.GetNthControlPointPosition(i, pos)
            label = self.markupsNode.GetNthControlPointLabel(i)
            points.append({
                "index": i,
                "label": label,
                "position": pos
            })
        return points

    def delete_point(self, pointIndex):
        """Delete a specific markup point"""
        if self.markupsNode is not None and slicer.mrmlScene.IsNodePresent(self.markupsNode):
            if pointIndex < self.markupsNode.GetNumberOfControlPoints():
                self.markupsNode.RemoveNthControlPoint(pointIndex)
                print(f"Deleted point {pointIndex}")
                return True
            else:
                print(f"Point index {pointIndex} does not exist")
                return False
        return False

    def clear_all_points(self):
        """Remove all markup points"""
        if self.markupsNode is not None and slicer.mrmlScene.IsNodePresent(self.markupsNode):
            self.markupsNode.RemoveAllControlPoints()
            print("Cleared all points")
            return True
        return False

    def is_listener_running(self):
        return self.listener_running

    def start_listener(self, host="127.0.0.1", port=18944):
        if self.listener_running:
            print("Listener already running")
            return
        
        ports_to_try = [port, 18945, 18946, 18947, 18948]
        
        def listener():
            actual_port = None
            try:
                self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                
                for try_port in ports_to_try:
                    try:
                        self.server_socket.bind((host, try_port))
                        actual_port = try_port
                        break
                    except OSError as e:
                        if try_port == ports_to_try[-1]:
                            raise
                        continue
                
                self.server_socket.listen(1)
                self.server_socket.settimeout(1.0)
                self.listener_running = True
                print(f"Slicer listener running on {host}:{actual_port}")
                
                while self.listener_running:
                    try:
                        conn, addr = self.server_socket.accept()
                        data = conn.recv(1024).decode("utf-8")
                        response = {"status": "error", "message": "Unknown command"}
                        
                        try:
                            command = json.loads(data)
                            action = command.get("action")
                            
                            if action == "move":
                                point = command.get("point", 0)
                                pos = command.get("position", [0, 0, 0])
                                success = self.move_markup_point(point, *pos)
                                response = {"status": "ok" if success else "error", 
                                          "pointIndex": point}
                            
                            elif action == "add":
                                pos = command.get("position", [0, 0, 0])
                                label = command.get("label")
                                pointIndex = self.add_markup_point(*pos, label=label)
                                response = {"status": "ok", "pointIndex": pointIndex, 
                                          "position": pos}
                            
                            elif action == "list":
                                points = self.list_points()
                                response = {"status": "ok", "points": points, 
                                          "count": len(points)}
                            
                            elif action == "delete":
                                point = command.get("point", 0)
                                success = self.delete_point(point)
                                response = {"status": "ok" if success else "error", 
                                          "deleted": point}
                            
                            elif action == "clear":
                                success = self.clear_all_points()
                                response = {"status": "ok" if success else "error"}
                            
                        except Exception as e:
                            print("Error handling command:", e)
                            response = {"status": "error", "message": str(e)}
                        
                        # Send response back to client
                        conn.sendall(json.dumps(response).encode("utf-8"))
                        conn.close()
                        
                    except socket.timeout:
                        continue
                    except Exception as e:
                        if self.listener_running:
                            print("Error in listener:", e)
                        
            except Exception as e:
                print(f"Failed to start listener: {e}")
            finally:
                if self.server_socket:
                    self.server_socket.close()
                self.listener_running = False
                print("Listener stopped")

        self.listener_thread = threading.Thread(target=listener, daemon=True)
        self.listener_thread.start()

    def stop_listener(self):
        if self.listener_running:
            self.listener_running = False
            if self.server_socket:
                try:
                    self.server_socket.close()
                except:
                    pass
            print("Stopping listener...")

#
# t3_ModuleTest
#

class t3_ModuleTest(ScriptedLoadableModuleTest):
    def setUp(self):
        slicer.mrmlScene.Clear(0)

    def runTest(self):
        self.setUp()
        self.test_t3_Module()

    def test_t3_Module(self):
        self.delayDisplay("Testing module")
        logic = t3_ModuleLogic.getInstance()
        logic.add_markup_point(0, 0, 0)
        self.assertTrue(logic.list_points())
        self.delayDisplay('Test passed!')