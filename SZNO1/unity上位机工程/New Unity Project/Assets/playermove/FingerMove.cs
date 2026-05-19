using UnityEngine;
using System.Collections;

public class FingerMove : MonoBehaviour {
	public float RotaeSpeed = 0f;
	public float RotaeSpeed_yaw = 0f;
	
	public float RotaeSpeed_roll = 0f;
	public Transform target;
	public float angel;
	public float angel_yaw;//yaw
	public float angel_roll;//yaw
	// Use this for initialization
	void Start () {
	
	}
	
	// Update is called once per frame
	void Update () {
		if(Input.GetKey(KeyCode.W))
		{
			angel+=RotaeSpeed;
			this.transform.eulerAngles = new Vector3(0,0,angel);
		}
		if (Input.GetKey(KeyCode.S))
		{
			this.transform.localEulerAngles = new Vector3(90,0,0);
		}
		if (Input.GetKey(KeyCode.E))
		{
			this.transform.RotateAround(target.position,Vector3.right,RotaeSpeed);
		}
		//if (Input.GetKey(KeyCode.A))
		//{
		//	this.transform.RotateAround(target.position,Vector3.forward,RotaeSpeed);
		//}
		//if (Input.GetKey(KeyCode.D))
		//{
		//	this.transform.RotateAround(target.position,Vector3.back,RotaeSpeed);
		//	Debug.Log(this.transform.localEulerAngles);
		//}
		//angel=RotaeSpeed-this.transform.localEulerAngles.z; 
		angel=RotaeSpeed-this.transform.eulerAngles.z;
		this.transform.RotateAround(target.position,target.forward,angel);


		angel_yaw=RotaeSpeed_yaw-angel_yaw;
		this.transform.RotateAround(target.position,target.up,angel_yaw);
		angel_yaw=RotaeSpeed_yaw;

		angel_roll=RotaeSpeed_roll-this.transform.eulerAngles.x;
		this.transform.RotateAround(target.position,target.right,angel_roll);
		
	}
}
