using UnityEngine;
using System.Collections;

public class CamMove : MonoBehaviour {

	// Use this for initialization
	void Start () {
	
	}
	public float RotaeSpeed = 1f;
	public float MoveSpeed = 0.1f;
	public Transform target;
	// Update is called once per frame
	void Update () {
		if(Input.GetKey(KeyCode.RightArrow))
		{
			this.transform.Rotate(Vector3.up,RotaeSpeed);

		}
		if(Input.GetKey(KeyCode.LeftArrow))
		{
			this.transform.Rotate(Vector3.down,RotaeSpeed);
		}
		if(Input.GetKey(KeyCode.UpArrow))
		{
			this.transform.Rotate(Vector3.right,RotaeSpeed);
			
		}
		if(Input.GetKey(KeyCode.DownArrow))
		{
			this.transform.Rotate(Vector3.left,RotaeSpeed);
		}


		if(Input.GetKey(KeyCode.T))
		{
			this.transform.Translate(Vector3.forward*MoveSpeed,Space.Self);
		}
		if(Input.GetKey(KeyCode.G))
		{
			this.transform.Translate(Vector3.back*MoveSpeed,Space.Self);
		}
		if(Input.GetKey(KeyCode.F))
		{
			this.transform.Translate(Vector3.left*MoveSpeed,Space.Self);
		}
		if(Input.GetKey(KeyCode.H))
		{
			this.transform.Translate(Vector3.right*MoveSpeed,Space.Self);
		}

	}
}
