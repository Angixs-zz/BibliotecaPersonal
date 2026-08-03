import com.jogamp.opengl.*;
import com.jogamp.opengl.awt.GLCanvas;
import com.jogamp.opengl.util.FPSAnimator;

import javax.swing.JFrame;

public class App implements GLEventListener {

    @Override
    public void init(GLAutoDrawable drawable) {
        System.out.println("OpenGL iniciado");
        GL2 gl = drawable.getGL().getGL2();
        gl.glClearColor(0f, 0f, 0f, 1f); // fondo negro
    }

    @Override
    public void display(GLAutoDrawable drawable) {
        GL2 gl = drawable.getGL().getGL2();

        gl.glClear(GL.GL_COLOR_BUFFER_BIT);

        // Triángulo RGB
        gl.glBegin(GL2.GL_TRIANGLES);

        gl.glColor3f(1, 0, 0);
        gl.glVertex2f(-0.5f, -0.5f);

        gl.glColor3f(0, 1, 0);
        gl.glVertex2f(0.5f, -0.5f);

        gl.glColor3f(0, 0, 1);
        gl.glVertex2f(0.0f, 0.5f);

        gl.glEnd();
    }

    @Override
    public void reshape(GLAutoDrawable drawable, int x, int y, int w, int h) {
        GL2 gl = drawable.getGL().getGL2();
        gl.glViewport(0, 0, w, h);
    }

    @Override
    public void dispose(GLAutoDrawable drawable) {
        System.out.println("OpenGL cerrado");
    }

    public static void main(String[] args) {
        GLProfile profile = GLProfile.get(GLProfile.GL2);
        GLCapabilities caps = new GLCapabilities(profile);
        GLCanvas canvas = new GLCanvas(caps);

        canvas.addGLEventListener(new App());

        JFrame frame = new JFrame("OpenGL desde cero");
        frame.setSize(800, 600);
        frame.add(canvas);
        frame.setDefaultCloseOperation(JFrame.EXIT_ON_CLOSE);
        frame.setLocationRelativeTo(null);
        frame.setVisible(true);

        new FPSAnimator(canvas, 60).start();
    }
}
