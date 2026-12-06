using UnityEngine;

namespace MyanmarChildhoodWorld
{
    /// <summary>
    /// Simple mobile- and keyboard-friendly 3D walking controller for the Blender-exported
    /// Myanmar student character (supports WASD / Arrow keys and virtual joystick input).
    /// </summary>
    [RequireComponent(typeof(CharacterController))]
    public class ThirdPersonStudentWalker : MonoBehaviour
    {
        [Header("Movement")]
        [SerializeField] private float walkSpeed = 2.4f;
        [SerializeField] private float rotationSpeed = 10f;
        [SerializeField] private float gravity = -18f;

        [Header("Animation")]
        [SerializeField] private Animator animator;
        [SerializeField] private string speedParam = "Speed";
        [SerializeField] private Transform cameraTransform;

        private CharacterController _controller;
        private float _verticalVelocity;
        private Vector2 _mobileInput;

        private void Awake()
        {
            _controller = GetComponent<CharacterController>();
            if (animator == null)
            {
                animator = GetComponentInChildren<Animator>();
            }
            if (cameraTransform == null && Camera.main != null)
            {
                cameraTransform = Camera.main.transform;
            }
        }

        /// <summary>Call from an on-screen mobile joystick UI to move the student.</summary>
        public void SetVirtualJoystick(Vector2 input)
        {
            _mobileInput = Vector2.ClampMagnitude(input, 1f);
        }

        private void Update()
        {
            Vector2 keyboard = new Vector2(Input.GetAxisRaw("Horizontal"), Input.GetAxisRaw("Vertical"));
            Vector2 moveInput = _mobileInput.sqrMagnitude > 0.001f ? _mobileInput : keyboard;
            moveInput = Vector2.ClampMagnitude(moveInput, 1f);

            Vector3 moveDir = ComputeCameraRelativeDirection(moveInput);

            if (moveDir.sqrMagnitude > 0.001f)
            {
                Quaternion targetRot = Quaternion.LookRotation(moveDir, Vector3.up);
                transform.rotation = Quaternion.Slerp(transform.rotation, targetRot, rotationSpeed * Time.deltaTime);
            }

            if (_controller.isGrounded && _verticalVelocity < 0f)
            {
                _verticalVelocity = -2f;
            }
            _verticalVelocity += gravity * Time.deltaTime;

            Vector3 velocity = moveDir * (walkSpeed * moveInput.magnitude) + Vector3.up * _verticalVelocity;
            _controller.Move(velocity * Time.deltaTime);

            if (animator != null)
            {
                animator.SetFloat(speedParam, moveInput.magnitude, 0.1f, Time.deltaTime);
            }
        }

        private Vector3 ComputeCameraRelativeDirection(Vector2 input)
        {
            if (input.sqrMagnitude < 0.001f)
            {
                return Vector3.zero;
            }

            if (cameraTransform == null)
            {
                return new Vector3(input.x, 0f, input.y).normalized;
            }

            Vector3 camForward = cameraTransform.forward;
            Vector3 camRight = cameraTransform.right;
            camForward.y = 0f;
            camRight.y = 0f;
            camForward.Normalize();
            camRight.Normalize();

            return (camForward * input.y + camRight * input.x).normalized;
        }
    }
}
