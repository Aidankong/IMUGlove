using UnityEngine;
using System.Collections;

public class angelTest : MonoBehaviour {
	public float angel=0;
	// Use this for initialization
	void Start () {
	
	}
	
	// Update is called once per frame
	void Update () {
		this.transform.eulerAngles = new Vector3(0,0,angel);
	}
}
