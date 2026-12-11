using System;
using System.Globalization;
using System.Reflection;
using System.Text;

internal static class FlightPlanJson
{
    internal static string Encode(object snapshot)
    {
        var json = new StringBuilder(16000);
        Write(json, snapshot);
        return json.ToString();
    }

    // The exported DTOs only contain fields of these types. Unity's JsonUtility
    // omits nested non-public DTO types and their arrays in a standalone add-on.
    private static void Write(StringBuilder json, object value)
    {
        if (value == null) { json.Append("null"); return; }
        if (value is string) { Text(json, (string)value); return; }
        if (value is bool) { json.Append((bool)value ? "true" : "false"); return; }
        if (value is int) { json.Append(((int)value).ToString(CultureInfo.InvariantCulture)); return; }
        if (value is double)
        {
            double number = (double)value;
            json.Append(double.IsNaN(number) || double.IsInfinity(number)
                ? "null" : number.ToString("R", CultureInfo.InvariantCulture));
            return;
        }
        if (value is Array)
        {
            json.Append('[');
            bool first = true;
            foreach (object item in (Array)value)
            {
                if (!first) json.Append(',');
                first = false;
                Write(json, item);
            }
            json.Append(']');
            return;
        }
        json.Append('{');
        bool firstField = true;
        foreach (FieldInfo field in value.GetType().GetFields(BindingFlags.Instance | BindingFlags.Public))
        {
            if (!firstField) json.Append(',');
            firstField = false;
            Text(json, field.Name);
            json.Append(':');
            Write(json, field.GetValue(value));
        }
        json.Append('}');
    }

    private static void Text(StringBuilder json, string value)
    {
        json.Append('"');
        foreach (char character in value)
        {
            if (character == '"' || character == '\\') json.Append('\\').Append(character);
            else if (character < 32 || char.IsSurrogate(character))
                json.Append("\\u").Append(((int)character).ToString("x4", CultureInfo.InvariantCulture));
            else json.Append(character);
        }
        json.Append('"');
    }
}
