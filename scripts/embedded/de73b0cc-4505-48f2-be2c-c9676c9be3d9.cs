// Grasshopper Script Instance
#region Usings
using System;
using System.Linq;
using System.Collections;
using System.Collections.Generic;
using System.Drawing;

using Rhino;
using Rhino.Geometry;

using Grasshopper;
using Grasshopper.Kernel;
using Grasshopper.Kernel.Data;
using Grasshopper.Kernel.Types;
#endregion

public class Script_Instance : GH_ScriptInstance
{
    #region Notes
    /* 
      Members:
        RhinoDoc RhinoDocument
        GH_Document GrasshopperDocument
        IGH_Component Component
        int Iteration

      Methods (Virtual & overridable):
        Print(string text)
        Print(string format, params object[] args)
        Reflect(object obj)
        Reflect(object obj, string method_name)
    */
    #endregion

// 定义全局变量来保存状态
private int currentState = 0;

    private void RunScript(bool Button1, bool Button2, ref object Output)
    {
    // 如果 Button1 被按下，设置状态为 1
    if (Button1)
    {
        currentState = 1;
    }
    // 如果 Button2 被按下，设置状态为 0
    else if (Button2)
    {
        currentState = 0;
    }
    
    // 输出当前状态
    Output = currentState;
    }
}
